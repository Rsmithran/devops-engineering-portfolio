from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

URL_RE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?", re.I)
# A URL followed immediately by a branch:  URL main, URL branch main, URL on main
URL_BRANCH_RE = re.compile(
    r"(https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?)"
    r"\s+(?:(?:branch|on|from|using)\s+)?([A-Za-z0-9._/-]+)", re.I
)
BRANCH_RE = re.compile(r"\b(?:branch|branches?)\s*(?:is|=|:)?\s*[`\"']?([A-Za-z0-9._/-]+)", re.I)
ON_BRANCH_RE = re.compile(r"\b(?:on|from|using)\s+[`\"']?([A-Za-z0-9._/-]+)", re.I)
ARTIFACT_RE = re.compile(r"\b[A-Za-z0-9_.-]+\.(?:dll|exe|zip|iso|msi|nupkg|tar|gz)\b", re.I)
SCENARIO_RE = re.compile(r"\b(success|successful|fail|failure|failing|abort|aborting|long|slow)\b", re.I)
ABORT_RE = re.compile(r"\b(cancel|abort|stop|terminate)\b", re.I)
ABORT_COMMAND_RE = re.compile(
    r"^(?:please\s+)?(?:cancel|abort|stop|terminate)\b"
    r"|\b(?:cancel|abort|stop|terminate)\s+(?:the\s+)?(?:active|current|latest|build|request)\b",
    re.I,
)
NEGATED_ABORT_RE = re.compile(r"\b(?:don't|dont|do\s+not|not)\s+(?:cancel|abort|stop|terminate)\b", re.I)
ACTIVE_QUERY_RE = re.compile(
    r"\b(?:what|which|show|list|how\s+many)\b.*\b(?:running|active|queued|builds?)\b"
    r"|\b(?:running|active|queued)\s+builds?\b",
    re.I,
)
STATUS_RE = re.compile(r"\b(?:status|state|progress|running|active|queued|builds?\s+running|builds?\s+active)\b", re.I)
HISTORY_RE = re.compile(r"\b(?:history|previous builds|build history)\b", re.I)
REQUEST_ID_RE = re.compile(r"\bBB-[A-F0-9]{10}\b", re.I)
BUILD_ACTION_RE = re.compile(r"\b(?:build|trigger|start|run|launch|execute|compile|package|rebuild)\b", re.I)
GREETING_RE = re.compile(r"^(?:hi|hello|hey|hey there|hi there|hello there|good morning|good afternoon|good evening|thanks|thank you|thx|how are you|what can you do|help|help me)$", re.I)

@dataclass
class ParsedItem:
    repo: str
    branch: str | None = None
    artifacts: list[str] = field(default_factory=list)
    scenario: str = "SUCCESS"

@dataclass
class ParsedRequest:
    action: str = "build"
    items: list[ParsedItem] = field(default_factory=list)
    raw: str = ""
    request_id: str | None = None


def valid_github_url(value: str) -> bool:
    try:
        p = urlparse(value)
        if p.scheme != "https" or p.netloc.lower() != "github.com":
            return False
        parts = [x for x in p.path.strip('/').split('/') if x]
        return len(parts) == 2 and all(parts)
    except Exception:
        return False


def normalize_repo(url: str) -> str:
    u = url.strip().rstrip('/')
    return u[:-4] if u.lower().endswith('.git') else u


def _clean_branch(value: str) -> str:
    return value.strip('`\"\'.,;:()[]{}')


def _extract_url_items(text: str) -> tuple[list[str], list[str | None]]:
    """Extract repositories and branches in URL order.

    Supports:
      URL main
      URL branch main
      URL on main
      URL URL URL on trunk
      URL branch main and URL branch trunk
      URL main and trunk                 -> same repository, two builds
      URL branch main and branch trunk   -> same repository, two builds
    """
    matches = list(URL_RE.finditer(text))
    if not matches:
        return [], []

    urls = [normalize_repo(m.group(0)) for m in matches]

    # Special case: one repository with two explicit branches.
    # This is deliberately deterministic and only applies when there is exactly
    # one URL. It prevents the second branch from being swallowed as prose.
    if len(matches) == 1:
        suffix = text[matches[0].end():]
        pair = re.search(
            r"(?:\bbranch(?:es)?\s+)?([A-Za-z0-9._/-]+)"
            r"\s*(?:,|\band\b)"
            r"\s*(?:\bbranch(?:es)?\s+)?([A-Za-z0-9._/-]+)",
            suffix,
            re.I,
        )
        if pair:
            a, b = _clean_branch(pair.group(1)), _clean_branch(pair.group(2))
            blocked = {
                "and", "then", "please", "build", "trigger", "start", "run",
                "launch", "execute", "with", "for", "give", "me", "artifacts",
                "artifact", "success", "successful", "failure", "failing",
                "fail", "abort", "aborting", "long", "slow",
            }
            if a.lower() not in blocked and b.lower() not in blocked and a.lower() != b.lower():
                return urls, [a, b]

    branches: list[str | None] = [None] * len(urls)

    # First prefer a branch written immediately after each URL.
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        between = text[start:end]
        direct = re.match(
            r"\s*(?:(?:branch|on|from|using)\s+)?([A-Za-z0-9._/-]+)",
            between,
            re.I,
        )
        if direct:
            candidate = _clean_branch(direct.group(1))
            if candidate.lower() not in {
                "and", "then", "please", "build", "trigger", "start",
                "run", "https", "http",
            }:
                branches[i] = candidate

    # If a single global branch is provided, apply it to all repositories.
    if len(matches) > 1:
        global_matches = list(BRANCH_RE.finditer(text))
        if not global_matches:
            global_matches = list(ON_BRANCH_RE.finditer(text))
        if len(global_matches) == 1:
            candidate = _clean_branch(global_matches[0].group(1))
            if candidate:
                branches = [b or candidate for b in branches]

    return urls, branches


def parse_prompt(text: str) -> ParsedRequest:
    raw = text.strip()
    low = raw.lower()
    request_match = REQUEST_ID_RE.search(raw)
    request_id = request_match.group(0).upper() if request_match else None

    # Fast conversational requests must never fall through to the remote AI model.
    # This keeps greetings/help responses immediate and avoids turning ordinary chat
    # into an accidental build request.
    if GREETING_RE.match(raw):
        return ParsedRequest(action="chat", raw=raw, request_id=request_id)

    # Control requests take priority over build wording when a request id exists.
    if not URL_RE.search(raw):
        if ABORT_COMMAND_RE.search(low) and not NEGATED_ABORT_RE.search(low):
            return ParsedRequest(action="abort", raw=raw, request_id=request_id)
        if ABORT_RE.search(low):
            # Informational / hypothetical abort questions must never execute a
            # destructive control action and must not fall through to "build".
            return ParsedRequest(action="chat", raw=raw, request_id=request_id)
    if (STATUS_RE.search(low) or ACTIVE_QUERY_RE.search(low)) and not URL_RE.search(raw):
        return ParsedRequest(action="status", raw=raw, request_id=request_id)
    if HISTORY_RE.search(low) and not URL_RE.search(raw):
        return ParsedRequest(action="history", raw=raw)

    urls, branches = _extract_url_items(raw)
    if not urls:
        if BUILD_ACTION_RE.search(raw):
            return ParsedRequest(action="build", raw=raw, request_id=request_id)
        return ParsedRequest(action="chat", raw=raw, request_id=request_id)

    artifacts = [a for a in ARTIFACT_RE.findall(raw) if a.lower() != 'github.git']
    scenario = "SUCCESS"
    m = SCENARIO_RE.search(raw)
    if m:
        s = m.group(1).lower()
        if s in {"fail", "failure", "failing"}:
            scenario = "FAILURE"
        elif s in {"abort", "aborting"}:
            scenario = "ABORT_TEST"
        elif s in {"long", "slow"}:
            scenario = "LONG"

    if len(urls) == 1 and len(branches) == 2:
        items = [
            ParsedItem(urls[0], branches[0], artifacts=artifacts.copy(), scenario=scenario),
            ParsedItem(urls[0], branches[1], artifacts=artifacts.copy(), scenario=scenario),
        ]
    else:
        items = [ParsedItem(u, branches[i], artifacts=artifacts.copy(), scenario=scenario) for i, u in enumerate(urls)]
    return ParsedRequest(action="build", items=items, raw=raw, request_id=request_id)
