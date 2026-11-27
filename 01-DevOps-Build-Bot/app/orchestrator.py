from __future__ import annotations

import re
import threading
import time
import uuid

from .artifacts import stage
from .jenkins.client import JenkinsClient, JenkinsError
from .models import BuildRequest
from .notifications.service import dispatch
from .parser import parse_prompt
from .registry import BuildRegistry, RegistryError
from .storage import Store


class Orchestrator:
    def __init__(self, settings, registry: BuildRegistry, jenkins: JenkinsClient, store: Store, ollama=None):
        self.settings = settings
        self.registry = registry
        self.jenkins = jenkins
        self.store = store
        self.ollama = ollama
        self._threads: dict[str, threading.Thread] = {}
        self._lock = threading.RLock()
        # Chat and live Streamlit fragments refresh independently. Share a short
        # reconciliation throttle so both panes see the same Jenkins state without
        # doubling Jenkins API traffic.
        self._last_ui_reconcile = 0.0

    def parse(self, text):
        p = parse_prompt(text)
        # Keep explicit URL/branch requests deterministic and fast. For natural
        # language that the deterministic parser cannot extract, use the configured
        # local Ollama model as the challenge-required AI extraction fallback.
        if p.items or p.action in {"abort", "status", "history"} or not self.ollama:
            return p
        try:
            data = self.ollama.extract(text)
            if not isinstance(data, dict):
                return p
            action = str(data.get("action", "build")).lower()
            if action not in {"build", "abort", "status", "history"}:
                return p
            if action != "build":
                return type(p)(action=action, raw=text, request_id=data.get("request_id"))
            # Build ParsedItem instances without coupling this fallback to the
            # extractor's response class.
            from .parser import ParsedItem
            parsed_items = [
                ParsedItem(str(item.get("repo", "")).strip(),
                           str(item.get("branch")).strip() if item.get("branch") is not None else None,
                           list(item.get("artifacts", []) or []),
                           "SUCCESS")
                for item in (data.get("items", []) or [])
                if str(item.get("repo", "")).strip()
            ]
            return type(p)(action="build", items=parsed_items, raw=text)
        except Exception:
            # AI failure must never break the deterministic build path.
            return p

    def submit(self, text, owner="developer", parsed=None):
        # Reuse a request parsed by the UI. Re-parsing the same message could
        # invoke the remote AI extractor a second time and made responses feel
        # unnecessarily slow. Build semantics are unchanged.
        p = parsed if parsed is not None else self.parse(text)
        if p.action in {"abort", "status", "history"}:
            return [], p.action
        if not p.items:
            raise ValueError(
                "Please provide one or more GitHub repository URLs and an explicit branch. "
                "Examples: 'build <URL> main' or '<URL> branch main'."
            )
        if any(i.branch is None for i in p.items):
            raise ValueError("Please provide the branch explicitly for every repository. BuildBot will not guess a branch.")

        created: list[BuildRequest] = []
        for item in p.items:
            if not item.repo.startswith("https://github.com/"):
                raise ValueError(f"Invalid GitHub URL: {item.repo}")
            d = self.registry.resolve(item.repo, item.branch)
            branch = self.registry.canonical_branch(item.repo, item.branch)
            known, msg = self.registry.remote_branch_exists(item.repo, branch)
            if known and "does not exist" in msg.lower():
                raise ValueError(f"{item.repo}: {msg}")

            rid = "BB-" + uuid.uuid4().hex[:10].upper()
            r = BuildRequest(
                rid,
                item.repo,
                branch,
                d.jenkins_job,
                d.id,
                item.artifacts,
                item.scenario,
                {
                    "GITHUB_URL": item.repo + ".git",
                    "BRANCH": branch,
                    "SCENARIO": item.scenario,
                },
                created_at=time.time(),
                triggered_by=owner,
            )
            self.store.save(r)
            try:
                q = self.jenkins.trigger(d.jenkins_job, r.parameters)
                r.queue_url = q
                r.status = "QUEUED"
                self.store.save(r)
            except Exception as e:
                r.status = "ERROR"
                r.error = str(e)
                self.store.save(r)
                raise

            t = threading.Thread(target=self._watch, args=(r.request_id,), daemon=True)
            t.start()
            self._threads[rid] = t
            created.append(r)
        return created, "build"

    def abort(self, rid, who="developer"):
        r = self.store.get(rid)
        if not r:
            raise ValueError("Build request not found.")
        if r.status == "QUEUED" and r.queue_url:
            self.jenkins.cancel_queue(r.queue_url)
            r.status = "CANCELLED"
            r.aborter = who
            r.abort_requested = False
            r.finished_at = time.time()
            self.store.save(r)
            r.notification_status = dispatch(self.settings, f"BuildBot {r.job} CANCELLED", self._message(r))
            self.store.save(r)
            return r
        if r.status == "RUNNING" and r.build_number:
            if not r.abort_requested:
                self.jenkins.abort(r.job, r.build_number)
                r.aborter = who
                r.abort_requested = True
                self.store.save(r)
            return r
        return r

    def status(self, rid):
        return self.store.get(rid)

    def reconcile_active(self, min_interval: float = 0.0):
        """Synchronize locally-active requests with authoritative Jenkins state.

        Streamlit chat/live fragments can execute independently. A short shared
        throttle keeps their state consistent while avoiding duplicate Jenkins
        polling. Background watcher threads continue to call _reconcile_one
        directly.
        """
        if min_interval > 0:
            now = time.monotonic()
            with self._lock:
                if now - self._last_ui_reconcile < min_interval:
                    return False
                self._last_ui_reconcile = now
        changed_any = False
        for r in list(self.store.active()):
            try:
                self._reconcile_one(r)
            except Exception as exc:
                current = self.store.get(r.request_id) or r
                # Keep transient API failures non-terminal, but do not let a
                # permanently stale request look active forever. The normal
                # _reconcile_one queue/build correlation handles disappearance.
                current.error = str(exc)
                self.store.save(current)
            else:
                changed_any = True
        return changed_any

    def completed_for(self, job: str, build_number: int | None):
        """Return the local terminal record for a Jenkins build, if known."""
        if not build_number:
            return None
        for r in self.store.recent(300):
            if r.job == job and r.build_number == int(build_number) and r.status in {"SUCCESS", "FAILURE", "ABORTED", "CANCELLED", "ERROR"}:
                return r
        return None

    def _watch(self, request_id: str):
        # The UI reconciliation is authoritative too, but this watcher means a
        # build continues to progress even when the browser isn't being viewed.
        while True:
            r = self.store.get(request_id)
            if not r or r.status not in {"QUEUED", "RUNNING"}:
                return
            try:
                changed = self._reconcile_one(r)
                r = self.store.get(request_id)
                if not r or r.status not in {"QUEUED", "RUNNING"}:
                    return
                time.sleep(max(1, self.settings.poll_seconds))
            except Exception as exc:
                r.error = str(exc)
                self.store.save(r)
                time.sleep(max(1, self.settings.poll_seconds))

    def _reconcile_one(self, r: BuildRequest) -> bool:
        """Reconcile one request against the authoritative Jenkins state.

        A queue item is not a durable identity: Jenkins can remove it after the
        executable has started. If that happens, correlate the request with the
        recent Jenkins build parameters so the UI cannot remain falsely QUEUED.
        """
        changed = False

        if r.status == "QUEUED" and r.queue_url:
            queue_gone = False
            try:
                q = self.jenkins.queue(r.queue_url)
            except Exception as exc:
                # A 404 from Jenkins means the queue item is gone. Other errors
                # are transient and must not make a healthy build look terminal.
                if getattr(getattr(exc, "response", None), "status_code", None) == 404 or "404" in str(exc):
                    queue_gone = True
                    q = {}
                else:
                    raise

            if q.get("cancelled"):
                r.status = "CANCELLED"
                r.finished_at = time.time()
                r.abort_requested = False
                changed = True
            else:
                executable = q.get("executable")
                if executable:
                    r.build_number = int(executable["number"])
                    r.build_url = executable.get("url")
                    r.started_at = r.started_at or time.time()
                    r.status = "RUNNING"
                    changed = True
                elif queue_gone or (time.time() - r.created_at) > 15:
                    # Queue API no longer knows the item. Look for the actual
                    # Jenkins build before declaring anything stale.
                    match = self.jenkins.find_matching_build(r.job, r.parameters, r.created_at)
                    if match:
                        r.build_number = int(match["number"])
                        r.build_url = match.get("url")
                        ts = (float(match.get("timestamp") or 0) / 1000.0) if match.get("timestamp") else time.time()
                        r.started_at = r.started_at or ts
                        r.status = "RUNNING" if match.get("building") else {
                            "SUCCESS": "SUCCESS", "FAILURE": "FAILURE", "ABORTED": "ABORTED"
                        }.get(match.get("result") or "ERROR", "ERROR")
                        if r.status != "RUNNING":
                            r.finished_at = r.finished_at or time.time()
                            self.store.save(r)
                            self._finalize(r)
                            return True
                        changed = True
                    elif queue_gone:
                        r.status = "ERROR"
                        r.error = "Jenkins queue item disappeared before BuildBot received a build number."
                        r.finished_at = time.time()
                        r.abort_requested = False
                        changed = True

        if r.status == "RUNNING" and r.build_number:
            try:
                info = self.jenkins.build(r.job, r.build_number)
            except Exception as exc:
                if getattr(getattr(exc, "response", None), "status_code", None) == 404 or "404" in str(exc):
                    match = self.jenkins.find_matching_build(r.job, r.parameters, r.created_at)
                    if match:
                        r.build_number = int(match["number"])
                        r.build_url = match.get("url")
                        info = match
                    else:
                        raise
                else:
                    raise

            # Jenkins result is authoritative. Some Windows demo jobs can leave
            # the executor in BUILDING for a short period after the console has
            # printed the successful dotnet build result. Prefer an explicit
            # Jenkins result, but provide a narrowly-scoped SUCCESS marker fallback
            # for the demo SUCCESS scenario so a stale RUNNING card cannot survive
            # for minutes after the actual build work has completed.
            result = info.get("result")
            if info.get("building") and not result:
                tail = self.jenkins.tail(r.job, r.build_number, 30)
                if tail != r.live_tail:
                    r.live_tail = tail
                    changed = True
                age = time.time() - float(info.get("timestamp") or int(r.created_at * 1000)) / 1000.0
                marker = str(getattr(self.settings, "jenkins_success_marker", "Build succeeded.") or "Build succeeded.")
                grace = int(getattr(self.settings, "jenkins_running_grace_seconds", 300) or 300)
                if r.scenario.upper() == "SUCCESS" and age >= grace and marker and any(marker.lower() in line.lower() for line in tail):
                    r.status = "SUCCESS"
                    r.finished_at = time.time()
                    r.failure_tail = tail[-25:]
                    r.live_tail = tail[-25:]
                    r.abort_requested = False
                    changed = True
                    # Persist the terminal state before _finalize() reloads the
                    # request for its artifact/notification work.
                    self.store.save(r)
                    self._finalize(r)
                    return True
            elif not info.get("building") or result:
                result = result or "ERROR"
                r.status = {"SUCCESS": "SUCCESS", "FAILURE": "FAILURE", "ABORTED": "ABORTED"}.get(result, "ERROR")
                r.finished_at = time.time()
                r.failure_tail = self.jenkins.tail(r.job, r.build_number, 25)
                r.live_tail = r.failure_tail.copy()
                if r.status == "ABORTED":
                    r.aborter = self._extract_aborter(r.failure_tail) or r.aborter or "Jenkins / unknown"
                r.abort_requested = False
                changed = True
                # Persist first: _finalize() deliberately reloads the request
                # from SQLite to serialize watcher/UI races.
                self.store.save(r)
                self._finalize(r)
                return True

        if changed:
            self.store.save(r)
        return changed

    def _finalize(self, r: BuildRequest):
        """Perform terminal work once; safe against watcher/UI races."""
        with self._lock:
            current = self.store.get(r.request_id)
            if current and current.notification_status:
                return
            if current:
                r = current

            if r.status == "SUCCESS" and r.build_number:
                try:
                    entries = self.jenkins.artifact_entries(r.job, r.build_number)
                    if r.artifacts:
                        wanted = {x.lower() for x in r.artifacts}
                        entries = [e for e in entries if e["relativePath"].split("/")[-1].lower() in wanted]
                    r.artifact_urls = [
                        {"name": e["fileName"], "url": e["url"]}
                        for e in entries
                    ]
                    raw = self.jenkins.download_artifacts(r.job, r.build_number, entries)
                    r.artifact_paths = stage(self.settings.artifact_root, r.request_id, raw)
                except Exception as exc:
                    # Keep Jenkins download links even when local staging fails.
                    r.error = f"Artifact staging failed: {exc}"

            self.store.save(r)
            r.notification_status = dispatch(
                self.settings,
                f"BuildBot {r.job} #{r.build_number or ''} {r.status}".strip(),
                self._message(r),
            )
            self.store.save(r)

    @staticmethod
    def _extract_aborter(lines):
        for line in reversed(lines):
            m = re.search(r"Aborted by\s+(.+)$", line, re.I)
            if m:
                return m.group(1).strip()
        return None

    def _message(self, r):
        lines = [
            f"BuildBot request {r.request_id}",
            f"Repository: {r.repository}",
            f"Branch: {r.branch}",
            f"Jenkins job: {r.job}",
            f"Status: {r.status}",
        ]
        if r.build_number:
            lines.append(f"Build: #{r.build_number}")
        if r.build_url:
            lines.append(f"Jenkins: {r.build_url}")
        if r.artifact_paths:
            lines.append("Artifacts:\n" + "\n".join(r.artifact_paths))
        if r.status in {"FAILURE", "ABORTED", "ERROR"}:
            if r.aborter:
                lines.append(f"Aborted by: {r.aborter}")
            if r.error:
                lines.append(f"Error: {r.error}")
            if r.failure_tail:
                lines.append("Last console lines:\n" + "\n".join(r.failure_tail[-25:]))
        return "\n".join(lines)
