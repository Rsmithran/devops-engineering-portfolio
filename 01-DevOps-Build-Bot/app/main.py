from __future__ import annotations

import html
import hashlib
import time
import streamlit as st

from app.config import settings
from app.jenkins.client import JenkinsClient, JenkinsError
from app.orchestrator import Orchestrator
from app.parser import valid_github_url, parse_prompt
from app.registry import BuildRegistry, RegistryError
from app.storage import Store
from app.ui import (
    css, hero, latest_result_card, render_history_table,
    sidebar_header, compact_live_card, auto_scroll_to_latest,
    resize_conversation_container,
)
from app.notifications.service import test_google_chat, test_email

st.set_page_config(
    page_title="BuildBot 4.5.17", page_icon="🤖",
    layout="wide", initial_sidebar_state="expanded",
)
css()


@st.cache_resource
def services():
    registry = BuildRegistry(settings.definitions_file)
    store = Store(settings.db_path)
    jenkins = JenkinsClient(
        settings.jenkins_url, settings.jenkins_username, settings.jenkins_api_token,
    )
    try:
        from app.ai.ollama import OllamaExtractor
        ollama = OllamaExtractor(
            settings.ollama_url, settings.ollama_model, settings.ollama_timeout,
            settings.ollama_verify_tls, settings.ollama_ca_bundle,
        )
    except Exception:
        ollama = None
    return registry, store, Orchestrator(settings, registry, jenkins, store, ollama), jenkins


registry, store, orch, jenkins = services()

for key, default in {
    # Restore the active workspace and conversation after a browser refresh.
    # SQLite stores only the conversation metadata; build state remains in the
    # existing builds table and is reconciled against Jenkins as usual.
    "first_load": not bool(store.get_app_state("workspace_open", False)),
    "messages": store.get_app_state("chat_messages", []) or [],
    "history_job": registry.all()[0].jenkins_job if registry.all() else "",
    "history_nonce": 0,
    "scroll_to_latest": False,
    "conversation_signature": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ─────────────────────────────────── SIDEBAR ──────────────────────────────────
with st.sidebar:
    sidebar_header()
    st.caption("BuildBot UI 4.5.17 · chat + live build tracking")
    st.divider()

    if st.button("🏠  New build request", use_container_width=True):
        st.session_state.first_load = True
        st.session_state.messages = []
        store.set_app_state("workspace_open", False)
        store.set_app_state("chat_messages", [])
        st.session_state.pop("seed", None)
        st.rerun()

    with st.expander("👥  Team queue & capacity", expanded=False):
        health_state = st.session_state.get("jenkins_health", "unknown")
        if health_state == "online":
            st.success("Jenkins online")
        elif health_state == "offline":
            st.error("Jenkins unavailable")
        else:
            st.info("Jenkins status is checked by the live tracker.")
        st.metric("Mapped BuildBot jobs", len(registry.all()))
        st.metric("Active BuildBot requests", len(store.active()))
        st.caption("Active count synchronised by the live tracker.")
        if st.button("🔎 Check Jenkins now", use_container_width=True, key="queue-check-jenkins"):
            try:
                health = jenkins.health()
                st.session_state.jenkins_health = "online"
                st.success(f"Jenkins online · {len(health.get('jobs', []))} jobs visible")
            except Exception as exc:
                st.session_state.jenkins_health = "offline"
                st.error(f"Jenkins unavailable: {exc}")

    with st.expander("📈  Jenkins build history", expanded=False):
        @st.fragment(run_every=5)
        def history_panel():
            jobs = [d.jenkins_job for d in registry.all()]
            if jobs:
                cur = st.session_state.history_job if st.session_state.history_job in jobs else jobs[0]
                sel = st.selectbox(
                    "Jenkins job", jobs, index=jobs.index(cur),
                    label_visibility="collapsed", key="history-job-select",
                )
                st.session_state.history_job = sel
                if st.button("🔄 Refresh history now", use_container_width=True, key="history-refresh"):
                    st.rerun()
                try:
                    render_history_table(
                        jenkins.history(sel, 10),
                        jenkins=jenkins, job=sel, store=store, orch=orch,
                    )
                except Exception as exc:
                    st.error(f"Could not load history: {exc}")
        history_panel()

    with st.expander("🩺  Diagnostics", expanded=False):
        st.caption(f"Jenkins: {settings.jenkins_url}")
        st.caption(f"Credentials: {'configured' if settings.jenkins_configured else 'missing'}")
        if settings.google_chat_webhook_url:
            st.success("Google Chat webhook: configured")
        else:
            st.warning("Google Chat webhook not configured in .env.")
        st.caption(f"Google Chat: {'enabled' if settings.google_chat_enabled else 'disabled'}")
        latest_notified = next((x for x in store.recent(50) if x.notification_status), None)
        if latest_notified:
            st.caption(f"Last notification: {latest_notified.job} #{latest_notified.build_number or '?'}")
            for note in latest_notified.notification_status:
                if note.startswith("Google Chat:"):
                    (st.success if "SENT" in note else st.error)(note)
        st.caption(f"Email: {'enabled' if settings.email_enabled else 'disabled'}")
        if settings.email_enabled:
            if settings.smtp_host.endswith("amazonaws.com") and not (settings.smtp_username and settings.smtp_password):
                st.warning("AWS SES: set SMTP_USERNAME and SMTP_PASSWORD in .env.")
            if st.button("✉️ Send email test", use_container_width=True):
                try:
                    test_email(settings); st.success("Email test delivered.")
                except Exception as exc:
                    st.error(str(exc)[:350])
        if st.button("🔎 Check Jenkins now", use_container_width=True):
            try:
                jenkins.health()
                st.session_state.jenkins_health = "online"
                st.success("Jenkins API is reachable.")
            except Exception as exc:
                st.error(str(exc))
        if settings.google_chat_webhook_url:
            if st.button("💬 Send Google Chat test", use_container_width=True):
                try:
                    r = test_google_chat(settings.google_chat_webhook_url)
                    st.success(f"Google Chat test delivered (HTTP {r['status_code']}).")
                except Exception as exc:
                    st.error(str(exc)[:350])
        st.markdown("**Repository → Jenkins mappings**")
        for definition in registry.all():
            st.caption(f"{definition.repository} → {definition.jenkins_job} · {', '.join(definition.branches)}")

    with st.expander("💡  Supported requests", expanded=False):
        st.markdown(
            """
            - **Build:** `build`, `trigger`, `start`, `run`, `launch`
            - **Status:** `status BB-XXXXXXXXXX`
            - **Abort:** `abort BB-XXXXXXXXXX`
            - **History:** `build history`
            - Branch on same line: `URL main`
            - Multiple URLs, one branch: `URL1 URL2 on trunk`
            """
        )


# ─────────────────────────────── FIRST-USE SCREEN ─────────────────────────────
if st.session_state.first_load:
    hero()
    st.markdown("## Start with an exact repository and branch")
    st.caption("Enter a real GitHub URL and branch. BuildBot validates them before opening the chat.")
    c1, c2 = st.columns([2.2, 1])
    with c1:
        repo = st.text_input(
            "GitHub repository URL",
            placeholder="https://github.com/example-owner/BuildBot-Demo-Hotfix.git",
        )
    with c2:
        branch = st.text_input("Branch", placeholder="main")
    if st.button("Validate & open BuildBot", type="primary", use_container_width=True):
        if not valid_github_url(repo):
            st.error("Enter a valid HTTPS GitHub URL: https://github.com/<owner>/<repo>.git")
        elif not branch.strip():
            st.error("Branch is required. BuildBot will never guess it.")
        else:
            try:
                registry.resolve(repo, branch.strip())
                known, msg = registry.remote_branch_exists(repo, branch.strip())
                if known and "does not exist" in msg.lower():
                    raise ValueError(msg)
                st.session_state.seed = f"Build {repo} branch {branch.strip()}"
                st.session_state.first_load = False
                store.set_app_state("workspace_open", True)
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    st.info("Demo branches: main, master, trunk.")
    st.stop()


# ───────────────────────── PROCESS FIRST-USE SEED ─────────────────────────────
if st.session_state.get("seed"):
    seed = st.session_state.pop("seed")
    st.session_state.messages.append({"role": "user", "content": seed})
    try:
        parsed_seed = orch.parse(seed)
        rs, _ = orch.submit(seed, parsed=parsed_seed)
        names = ", ".join(r.job for r in rs)
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"🚀 **Build accepted** · {names}.",
            "request_ids": [r.request_id for r in rs],
            "kind": "build",
        })
        st.session_state.scroll_to_latest = True
        st.session_state.conversation_signature = None
    except (ValueError, RegistryError, JenkinsError) as exc:
        st.session_state.messages.append({
            "role": "assistant", "content": f"❌ {exc}",
            "request_ids": [], "kind": "error",
        })
    except Exception as exc:
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"❌ Unexpected error: {type(exc).__name__}: {exc}",
            "request_ids": [], "kind": "error",
        })
    store.set_app_state("chat_messages", st.session_state.messages)
    store.set_app_state("workspace_open", True)


# ─────────────────────────── CHAT PROMPT HANDLER ──────────────────────────────
# At page scope — submitting triggers a full-page rerun so the new message is
# in session_state.messages before any fragment re-executes.
# NO st.rerun() after processing — the current execution already has the message.
prompt = st.chat_input("Build a repo, ask for status, or just say hi…")

if prompt:
    # Fixed overlay gives immediate feedback without inserting a row into the
    # page layout. Local greetings/status requests resolve immediately; build
    # requests keep this visible while repository validation/Jenkins submission runs.
    processing_notice = st.empty()
    processing_notice.markdown(
        '<div class="bb-request-processing" role="status" aria-live="polite">'
        '⏳ Processing your request…</div>',
        unsafe_allow_html=True,
    )
    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        parsed = parse_prompt(prompt)

        if parsed.action == "abort":
            if parsed.request_id:
                target_id = parsed.request_id
            else:
                active_now = sorted(
                    store.active(), key=lambda x: (x.created_at, x.request_id), reverse=True,
                )
                if len(active_now) == 1:
                    target_id = active_now[0].request_id
                elif not active_now:
                    raise ValueError("There are no active builds to abort.")
                else:
                    ids = ", ".join(x.request_id for x in active_now[:6])
                    raise ValueError(f"More than one build is active. Specify: {ids}")
            r = orch.abort(target_id)
            msg = f"🛑 **Abort requested.** `{r.request_id}` — Jenkins will confirm."
            request_ids = [r.request_id]
            response_kind = "abort"

        elif parsed.action == "status":
            if parsed.request_id:
                r = orch.status(parsed.request_id)
                if not r:
                    raise ValueError(f"Build request `{parsed.request_id}` was not found.")
                msg = (
                    f"📊 `{r.request_id}` · **{r.status}** · `{r.job}` · branch `{r.branch}`"
                    + (f" · build `#{r.build_number}`" if r.build_number else "")
                )
                request_ids = [r.request_id]
                response_kind = "status"
            else:
                active_now = sorted(
                    store.active(), key=lambda x: (x.created_at, x.request_id), reverse=True,
                )
                if not active_now:
                    recent = store.terminal(1)
                    msg = "📊 No builds are currently active." + (
                        f" Latest: **{recent[0].status}** #{recent[0].build_number or '?'}."
                        if recent else ""
                    )
                    request_ids = []
                else:
                    lines = [f"📊 **{len(active_now)} active build(s)**"]
                    for item in active_now[:8]:
                        num = f" #{item.build_number}" if item.build_number else ""
                        lines.append(
                            f"• `{item.request_id}` · **{item.status}{num}**"
                            f" · `{item.job}` · `{item.branch}`"
                        )
                    if len(active_now) > 8:
                        lines.append(f"• …and {len(active_now) - 8} more")
                    msg = "\n".join(lines)
                    request_ids = [x.request_id for x in active_now]
                response_kind = "status"

        elif parsed.action == "history":
            msg = "📈 Open **Jenkins build history** in the left sidebar."
            request_ids = []
            response_kind = "history"

        elif parsed.action == "chat":
            low = prompt.strip().lower()
            if low in {"hi", "hello", "hey", "hey there", "hi there", "hello there"}:
                msg = "👋 Hi! I'm BuildBot. Give me a GitHub repository URL and branch to start a build."
            elif low in {"good morning", "good afternoon", "good evening"}:
                msg = "👋 Good day! Ready to build, track, abort, or show history."
            elif low in {"thanks", "thank you", "thx"}:
                msg = "😊 You're welcome. BuildBot is ready for the next request."
            elif low in {"help", "help me", "what can you do", "how are you"}:
                msg = (
                    "🤖 I can build trusted GitHub repositories, track Jenkins live, "
                    "abort active builds, show history, and provide completed artifacts."
                )
            else:
                msg = (
                    "🤖 I can build a trusted GitHub repository, show build status/history, "
                    "abort an active build, and provide completed artifacts. "
                    "Include the repository URL and branch for a new build."
                )
            request_ids = []
            response_kind = "chat"

        else:
            # Show a "Processing…" placeholder immediately while submit runs
            # (registry.remote_branch_exists makes a GitHub API call, up to 8s).
            placeholder_idx = len(st.session_state.messages)
            st.session_state.messages.append({
                "role": "assistant",
                "content": "⏳ **Processing your build request…** Validating repository and branch.",
                "request_ids": [],
                "kind": "processing",
            })
            st.session_state.scroll_to_latest = True

            rs, _ = orch.submit(prompt, parsed=parsed)

            real_msg = (
                "\n".join(
                    f"🚀 **Build request accepted** · `{r.job}` · branch `{r.branch}`"
                    for r in rs
                )
                + "\n\n⏳ **Submitted to Jenkins.** "
                "Watch the Live builds panel on the right for real-time progress."
            )
            st.session_state.messages[placeholder_idx] = {
                "role": "assistant",
                "content": real_msg,
                "request_ids": [r.request_id for r in rs],
                "kind": "build",
            }
            msg = None
            request_ids = []
            response_kind = "build"

        if msg is not None:
            st.session_state.messages.append({
                "role": "assistant",
                "content": msg,
                "request_ids": request_ids,
                "kind": response_kind,
            })
        st.session_state.scroll_to_latest = True
        processing_notice.empty()

    except (ValueError, RegistryError, JenkinsError) as exc:
        if "processing_notice" in locals():
            processing_notice.empty()
        if (
            st.session_state.messages
            and st.session_state.messages[-1].get("kind") == "processing"
        ):
            st.session_state.messages.pop()
        st.session_state.messages.append({
            "role": "assistant", "content": f"❌ {exc}",
            "request_ids": [], "kind": "error",
        })
        st.session_state.scroll_to_latest = True
    except Exception as exc:
        if "processing_notice" in locals():
            processing_notice.empty()
        if (
            st.session_state.messages
            and st.session_state.messages[-1].get("kind") == "processing"
        ):
            st.session_state.messages.pop()
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"❌ Unexpected error: {type(exc).__name__}: {exc}",
            "request_ids": [], "kind": "error",
        })
        st.session_state.scroll_to_latest = True
    store.set_app_state("chat_messages", st.session_state.messages)
    store.set_app_state("workspace_open", True)
    # NO st.rerun() — current execution already contains the new messages.


# ──────────────────────────── BUILD WORKSPACE ─────────────────────────────────
# Two columns: left 69% (chat), right 31% (live builds).
# CSS makes each column a flex-column that fills 100vh independently.
left, right = st.columns([2.55, 1.0], gap="small")


def _render_one_message(message: dict) -> None:
    """Render one conversation turn with live build status."""
    role = message["role"]
    with st.chat_message(role):
        st.markdown(message["content"])

        request_ids = message.get("request_ids", [])
        if role != "assistant" or not request_ids:
            return

        for rid in request_ids:
            current = store.get(rid)
            if not current:
                continue
        for rid in request_ids:
            current = store.get(rid)
            if not current:
                continue
            # Give every build its own normal-flow card. This prevents multiple
            # request results/artifact widgets from visually merging in one turn.
            with st.container(border=True, key=f"bb-chat-result-{rid}"):
                status = current.status
                build_num = f" #{current.build_number}" if current.build_number else ""

                # ── Active states ─────────────────────────────────────────────
                if status in {"VALIDATING", "QUEUED", "RUNNING"}:
                    if status == "RUNNING":
                        elapsed = max(0, time.time() - current.started_at) if current.started_at else 0
                        elapsed_txt = f" · {elapsed:.0f}s"
                        try:
                            est = store.estimated_duration(current.job, 5)
                            if est and est > elapsed:
                                rem = int(est - elapsed)
                                elapsed_txt += f" · ~{rem // 60}m {rem % 60:02d}s left"
                        except Exception:
                            pass
                        label = f"🟡 RUNNING{build_num}{elapsed_txt}"
                        cls = "bb-badge bb-badge-running"
                    elif status == "QUEUED":
                        label = f"🔵 QUEUED{build_num} · waiting for executor"
                        cls = "bb-badge bb-badge-queued"
                    else:
                        label = "🔎 VALIDATING · confirming build config"
                        cls = "bb-badge bb-badge-other"
                    st.markdown(
                        f'<div class="{cls}">{html.escape(label)}</div>'
                        f'<div class="bb-badge-sub">'
                        f'{html.escape(current.job)} · branch <code>{html.escape(current.branch)}</code>'
                        f' · <em>see Live builds panel →</em>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                # ── Terminal states ───────────────────────────────────────────
                elif status == "SUCCESS":
                    st.markdown(
                        f'<div class="bb-badge bb-badge-success">🟢 SUCCESS{build_num}</div>',
                        unsafe_allow_html=True,
                    )
                    st.success("Build completed successfully.")
                    from app.ui import _artifact_downloads
                    _artifact_downloads(current, orch, f"chat-{current.request_id}")

                elif status == "FAILURE":
                    st.markdown(
                        f'<div class="bb-badge bb-badge-failure">🔴 FAILED{build_num}</div>',
                        unsafe_allow_html=True,
                    )
                    st.error("Build failed. See Jenkins console in history.")
                    if current.failure_tail:
                        st.code("\n".join(current.failure_tail[-10:]), language="text")

                elif status == "ABORTED":
                    st.markdown(
                        f'<div class="bb-badge bb-badge-aborted">🛑 ABORTED{build_num}</div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(f"Aborted{(' by ' + current.aborter) if current.aborter else ''}.")

                elif status == "CANCELLED":
                    st.markdown(
                        '<div class="bb-badge bb-badge-other">⚪ CANCELLED</div>',
                        unsafe_allow_html=True,
                    )
                    st.caption("Queued build was cancelled before Jenkins started it.")

                elif status == "ERROR":
                    st.markdown(
                        '<div class="bb-badge bb-badge-error">⚠️ ERROR</div>',
                        unsafe_allow_html=True,
                    )
                    if current.error:
                        st.caption(f"Error: {current.error[:200]}")


def _build_signature() -> tuple:
    return tuple(
        (
            m.get("role"),
            m.get("content"),
            tuple(
                (
                    rid,
                    (store.get(rid).status if store.get(rid) else "MISSING"),
                    (store.get(rid).build_number if store.get(rid) else None),
                )
                for rid in m.get("request_ids", [])
            ),
        )
        for m in st.session_state.messages
    )


# ── LEFT PANE ─────────────────────────────────────────────────────────────────
with left:
    st.markdown(
        '<div class="bb-pane-header">'
        '<h2>💬 Build control center</h2>'
        '<p>Chat, start builds, and follow results.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    @st.fragment(run_every=2)
    def conversation_panel():
        # Pure SQLite reader — never calls reconcile_active.
        # The live panel writes fresh Jenkins state every 2 s; this pane reads it.
        sig = _build_signature()
        changed = sig != st.session_state.get("conversation_signature")
        st.session_state.conversation_signature = sig

        messages = st.session_state.messages

        if not messages:
            # Empty state — shown before any conversation
            st.markdown(
                '<div class="bb-chat-empty">'
                '<div class="bb-chat-empty-icon">💬</div>'
                '<div><strong>BuildBot is ready.</strong></div>'
                '<div>Type a GitHub URL and branch below to start a Jenkins build, '
                'or ask for help.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
        else:
            # The keyed shell owns scrolling through CSS. Avoid a fixed-height
            # Streamlit container here: it creates a nested scroll region.
            with st.container(border=False, key="bb-conversation-scroll"):
                for message in messages:
                    _render_one_message(message)

        # Follow new chat exchanges, not Jenkins polling updates. Status changes
        # are rendered inline without pulling a user away from older messages.
        message_signature = tuple(
            (m.get("role"), m.get("content"), m.get("kind"), tuple(m.get("request_ids", [])))
            for m in messages
        )
        message_key = hashlib.sha256(repr(message_signature).encode("utf-8")).hexdigest()
        new_exchange = message_key != st.session_state.get("chat_message_signature")
        st.session_state.chat_message_signature = message_key
        resize_conversation_container(message_key)
        if st.session_state.pop("scroll_to_latest", False) or new_exchange:
            auto_scroll_to_latest()

    conversation_panel()


# ── RIGHT PANE ────────────────────────────────────────────────────────────────
with right:
    st.markdown(
        '<div class="bb-pane-header bb-live-header">'
        '<h2>📡 Live builds</h2>'
        '<p>Live Jenkins status · completed builds move to history.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    @st.fragment(run_every=2)
    def live_build_panel():
        # Sole driver of Jenkins reconciliation.
        # The conversation pane reads the state this panel writes to SQLite.
        try:
            orch.reconcile_active(min_interval=0.0)
            st.session_state.jenkins_health = "online"
        except Exception:
            st.session_state.jenkins_health = "offline"
            st.caption("⚠️ Jenkins sync temporarily unavailable.")

        # Same single-owner scroll contract as chat; keep live pane independent.
        with st.container(border=False, key="bb-live-scroll"):
            active = sorted(
                store.active(),
                key=lambda x: (1 if x.status == "RUNNING" else 0, x.created_at, x.request_id),
                reverse=True,
            )
            recent_terminal = store.terminal(20)

            if active:
                running_count = sum(1 for x in active if x.status == "RUNNING")
                queued_count  = sum(1 for x in active if x.status == "QUEUED")
                st.markdown(
                    f'<div class="bb-live-panel-note">'
                    f'<strong>{len(active)} active</strong> · '
                    f'🟡 {running_count} running · 🔵 {queued_count} queued'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                current = active[0]
                st.markdown(
                    '<div class="bb-current-build-label">Current build</div>',
                    unsafe_allow_html=True,
                )
                compact_live_card(current, orch, dense=False, show_console=True)
                others = active[1:]
                if others:
                    st.markdown(
                        f'<div class="bb-live-panel-note">'
                        f'<strong>{len(others)} more</strong> · scroll to view.'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    for request in others:
                        compact_live_card(request, orch, dense=True, show_console=False)
            elif recent_terminal:
                latest_result_card(recent_terminal[0], orch)
            else:
                st.info("No active build. Start one from the chat on the left.")

    live_build_panel()
