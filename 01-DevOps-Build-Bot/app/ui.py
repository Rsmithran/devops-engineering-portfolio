from __future__ import annotations

import html
import time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from .models import BuildRequest

STATUS = {
    "SUCCESS":   ("🟢", "SUCCESS",   "success"),
    "FAILURE":   ("🔴", "FAILED",    "failure"),
    "ABORTED":   ("🛑", "ABORTED",   "aborted"),
    "CANCELLED": ("⚪", "CANCELLED", "cancelled"),
    "QUEUED":    ("🔵", "QUEUED",    "queued"),
    "RUNNING":   ("🟡", "RUNNING",   "running"),
    "VALIDATING":("🔎", "VALIDATING","validating"),
    "ERROR":     ("⚠️", "ERROR",     "error"),
}


def css() -> None:
    st.markdown(
        """
        <style>
        /* ════════════════════════════════════════════════════════════════════
           GLOBAL — safe for ALL pages (only .bb-* classes + sidebar)
           ════════════════════════════════════════════════════════════════════ */
        :root {
            --bb-accent: #4f46e5;   /* indigo-600  */
            --bb-surface: #f8fafc;  /* slate-50    */
            --bb-border: #e2e8f0;   /* slate-200   */
            --bb-text: #0f172a;     /* slate-900   */
            --bb-muted: #64748b;    /* slate-500   */
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 5rem;
            max-width: 1580px;
        }
        [data-testid="stSidebar"] {
            background: #f8fafc;
            border-right: 1px solid #e2e8f0;
        }
        [data-testid="stSidebar"] .block-container {
            padding: .9rem .7rem 1.5rem;
        }

        /* ════════════════════════════════════════════════════════════════════
           PAGE 1 — Hero / first-use  (unchanged, exact original values)
           ════════════════════════════════════════════════════════════════════ */
        .bb-brand {
            display:flex; align-items:center; gap:.55rem;
            font-weight:800; font-size:1.45rem; color:#303644;
        }
        .bb-brand-icon {
            width:32px; height:32px; display:grid; place-items:center;
            border-radius:10px; background:#eef2ff;
        }
        .bb-subtitle { color:#64748b; font-size:.86rem; margin:.2rem 0 .8rem; }
        .bb-top {
            padding:1.35rem 1.6rem; border:1px solid #e2e8f0;
            border-radius:18px; background:#f8fafc; margin-bottom:1rem;
        }
        .bb-top h1 { margin:0; font-size:2.15rem; color:#303644; }
        .bb-top p  { color:#64748b; font-size:.95rem; margin:.35rem 0 .8rem; }
        .bb-pill {
            display:inline-block; padding:.3rem .62rem; border-radius:999px;
            background:#eef2ff; margin-right:.35rem; color:#475569; font-size:.75rem;
        }

        /* ════════════════════════════════════════════════════════════════════
           PAGE 2 — Chat workspace layout
           ════════════════════════════════════════════════════════════════════ */

        /* The workspace must not inherit Streamlit's document-level scroll.
           Only the chat and live-build containers scroll; otherwise a rerun can
           leave the entire workspace offset and hide both headers/messages. */
        body:has(.bb-pane-header),
        body:has(.bb-pane-header) #root,
        body:has(.bb-pane-header) [data-testid="stAppViewContainer"],
        body:has(.bb-pane-header) [data-testid="stMain"],
        body:has(.bb-pane-header) section.main,
        body:has(.bb-pane-header) [data-testid="stMainBlockContainer"] {
            height: 100vh !important;
            max-height: 100vh !important;
            min-height: 0 !important;
            overflow: hidden !important;
        }
        body:has(.bb-pane-header) [data-testid="stMainBlockContainer"] {
            padding-top: 1.25rem !important;
            padding-bottom: 5.25rem !important;
        }

        /* ── Pane headers ────────────────────────────────────────────────── */
        .bb-pane-header {
            padding: .5rem 0 .65rem;
            background: #ffffff;
            border-bottom: 2px solid var(--bb-border);
            margin-bottom: .6rem;
            position: relative;
            top: auto;
            z-index: 2;
        }
        /* Stable scrolling contract: each keyed pane shell is the ONLY
           vertical scroll owner. Do not set a fixed height on Streamlit's
           nested BorderWrapper/VerticalBlock; that creates nested scrollers
           and causes the scroll position to jump on Streamlit reruns. */
        .st-key-bb-conversation-scroll,
        .st-key-bb-live-scroll {
            display: block !important;
            box-sizing: border-box !important;
            min-height: 220px !important;
            height: calc(100vh - 15.5rem) !important;
            max-height: calc(100vh - 15.5rem) !important;
            overflow-y: auto !important;
            overflow-x: hidden !important;
            overscroll-behavior-y: contain !important;
            overscroll-behavior-x: none !important;
            scrollbar-gutter: stable;
            scroll-behavior: auto;
            align-self: stretch !important;
            border-radius: 12px;
            background: #ffffff;
        }
        /* Inner Streamlit wrappers expand naturally and never scroll. */
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-bb-live-scroll [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlock"],
        .st-key-bb-live-scroll [data-testid="stVerticalBlock"] {
            height: auto !important;
            min-height: 0 !important;
            max-height: none !important;
            overflow: visible !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlock"],
        .st-key-bb-live-scroll [data-testid="stVerticalBlock"] {
            min-height: 0 !important;
            height: auto !important;
            max-height: none !important;
            justify-content: flex-start !important;
            align-content: flex-start !important;
            align-items: stretch !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stChatMessage"] {
            width: 100% !important;
            margin: .25rem 0 .55rem !important;
            align-self: stretch !important;
        }
        /* Keep the two pane headers visible and reserve their own space above
           each scroll viewport. Only the inner pane contents scroll. */
        .bb-pane-header { flex: 0 0 auto !important; }
        .st-key-bb-conversation-scroll,
        .st-key-bb-live-scroll { flex: 0 1 auto !important; }
        /* A fixed, non-layout-shifting notice while the current request is handled. */
        .bb-request-processing {
            position: fixed; top: 4.6rem; left: 38%; right: 30%; z-index: 1000;
            padding: .55rem .85rem; border-radius: 10px;
            background: rgba(239,246,255,.97); border: 1px solid #bfdbfe;
            box-shadow: 0 5px 18px rgba(15,23,42,.10);
            color: #1d4ed8; font-size: .84rem; font-weight: 650;
            pointer-events: none; backdrop-filter: blur(6px);
        }
        @media (max-width: 900px) {
            .bb-request-processing { left: 1rem; right: 1rem; top: 4.2rem; }
        }
        .bb-pane-header h2 {
            margin: 0; color: var(--bb-text);
            font-size: 1.45rem; font-weight: 800; line-height: 1.2;
        }
        .bb-pane-header p {
            color: var(--bb-muted); font-size: .8rem;
            margin: .2rem 0 0; line-height: 1.35;
        }
        /* Right pane header accent */
        .bb-live-header {
            border-left: 3px solid #4f46e5;
            padding-left: .7rem;
            background: var(--bb-surface);
        }
        .bb-live-header h2 { font-size: 1.3rem; color: #1e293b; }

        /* ── Chat input ── fixed to viewport, anchored under left column ─── */
        /* position:fixed is the CORRECT approach — it pins the input bar to
           the bottom of the screen without adding height to the page.         */
        [data-testid="stChatInput"] {
            position: fixed !important;
            left: 1rem !important; /* JS aligns this to the actual conversation column */
            right: 1rem !important;
            bottom: .85rem !important;
            width: auto !important;
            max-width: none !important;
            min-width: 0 !important;
            z-index: 2000 !important;
            margin: 0 !important;
            transform: none !important;
        }
        /* White pill behind the input */
        [data-testid="stChatInput"]::before {
            content: ""; position: absolute;
            inset: -.55rem -.7rem -.55rem -.7rem;
            z-index: -1; border-radius: 16px;
            background: #ffffff;
            box-shadow: 0 -3px 16px rgba(15,23,42,.08);
            border: 1px solid #e2e8f0;
        }
        [data-testid="stChatInput"] > div {
            box-shadow: 0 4px 18px rgba(15,23,42,.10) !important;
            border: 1px solid #cbd5e1 !important;
            background: #ffffff !important;
            border-radius: 14px !important;
        }

        /* Conversation shell is not a second scroller. The nested native
           BorderWrapper above owns vertical scrolling for both panes. */
        .st-key-bb-conversation-scroll,
        .st-key-bb-live-scroll {
            border-radius: 12px;
            background: #ffffff;
        }
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlockBorderWrapper"] {
            scroll-padding-bottom: 5rem;
        }
        /* Messages flow top-to-bottom; padding-bottom clears fixed input */
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlock"] {
            display: flex;
            flex-direction: column;
            gap: 0;
            padding-bottom: 5rem;
        }

        /* ── Kill Streamlit's yellow/coloured chat message backgrounds ───── */
        [data-testid="stChatMessage"]        { background: transparent !important; }
        [data-testid="stChatMessageContent"] { background: transparent !important; }

        /* ── Empty-state placeholder ─────────────────────────────────────── */
        .bb-chat-empty {
            min-height: 400px;
            display: flex; flex-direction: column;
            align-items: center; justify-content: center;
            gap: .6rem;
            color: #94a3b8; font-size: .92rem; text-align: center;
        }
        .bb-chat-empty-icon { font-size: 2.4rem; opacity: .35; }

        /* ── Build status badges (inside conversation) ───────────────────── */
        .bb-badge {
            display: inline-flex; align-items: center; gap: .35rem;
            padding: .24rem .55rem; border-radius: 999px;
            font-size: .74rem; font-weight: 700; line-height: 1.3;
            margin: .35rem 0 .05rem; cursor: default; white-space: nowrap;
        }
        .bb-badge-running  { background:#fef3c7 !important; color:#92400e !important; border:1px solid #fde68a; }
        .bb-badge-queued   { background:#dbeafe !important; color:#1d4ed8 !important; border:1px solid #bfdbfe; }
        .bb-badge-success  { background:#dcfce7 !important; color:#166534 !important; border:1px solid #bbf7d0; }
        .bb-badge-failure  { background:#fee2e2 !important; color:#991b1b !important; border:1px solid #fecaca; }
        .bb-badge-aborted  { background:#ffedd5 !important; color:#9a3412 !important; border:1px solid #fed7aa; }
        .bb-badge-error    { background:#fef9c3 !important; color:#854d0e !important; border:1px solid #fde68a; }
        .bb-badge-other    { background:#f1f5f9 !important; color:#475569 !important; border:1px solid #e2e8f0; }
        .bb-badge-sub {
            color: #64748b; font-size: .72rem;
            margin: .05rem 0 .3rem; line-height: 1.35;
            background: transparent !important;
        }

        /* ── Live builds panel cards ─────────────────────────────────────── */
        .bb-live-title { font-weight:800; color:#0f172a; font-size:.94rem; }
        .bb-live-job   { color:#334155; }
        .bb-live-status {
            display:inline-flex; align-items:center; gap:.35rem;
            font-weight:700; font-size:.81rem;
            padding:.26rem .58rem; border-radius:999px;
            margin:.38rem 0 .3rem;
        }
        .bb-live-running { background:#fef3c7; color:#92400e; }
        .bb-live-queued  { background:#dbeafe; color:#1d4ed8; }
        .bb-live-success { background:#dcfce7; color:#166534; }
        .bb-live-failure { background:#fee2e2; color:#991b1b; }
        .bb-live-aborted { background:#ffedd5; color:#9a3412; }
        .bb-live-error   { background:#fef9c3; color:#854d0e; }
        .bb-live-sub     { color:#475569; font-size:.8rem; line-height:1.35; }
        .bb-live-current {
            color:#94a3b8; font-size:.68rem; margin-top:.28rem;
            word-break:break-all; letter-spacing:.01em;
        }
        .bb-current-build-label {
            font-size:.62rem; font-weight:800; letter-spacing:.08em;
            color:#94a3b8; margin:.05rem 0 .22rem; text-transform:uppercase;
        }
        .bb-live-panel-note {
            padding:.3rem .52rem; border-radius:7px;
            background:#f8fafc; border:1px solid #e2e8f0;
            margin-bottom:.38rem; font-size:.72rem; color:#64748b;
        }
        /* Processing banner — visible during active build */
        .bb-processing-banner {
            margin:.32rem 0 .38rem; padding:.42rem .62rem;
            border-radius:9px;
            background:#eff6ff; border:1px solid #bfdbfe;
            color:#1e40af; font-weight:600; font-size:.78rem;
        }
        .bb-processing-sub { color:#475569; font-size:.72rem; margin-top:.1rem; }
        /* Live console output */
        .bb-console {
            font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
            font-size: .66rem; line-height: 1.28;
            background: #0f172a; color: #e2e8f0;
            padding: .5rem; border-radius: 7px;
            max-height: 130px; overflow-y: auto;
            white-space: pre-wrap; margin-top: .32rem;
        }

        /* ── Artifacts ───────────────────────────────────────────────────── */
        .bb-sftp {
            display:block !important; position:relative !important; z-index:1;
            box-sizing:border-box; width:100%; max-width:100%; min-width:0;
            color:#475569; font-size:.72rem; line-height:1.45;
            margin:.55rem 0 .75rem !important; padding:.42rem .55rem;
            border:1px solid #e2e8f0; border-radius:8px; background:#f8fafc;
            overflow-wrap:anywhere; word-break:break-word; white-space:normal;
        }
        .bb-sftp code { white-space:normal !important; overflow-wrap:anywhere !important; word-break:break-word !important; }
        .bb-artifact-box {
            border:1px solid #bfdbfe; border-radius:10px;
            background:#f8fbff; padding:.55rem; margin:.4rem 0 .5rem;
        }
        .bb-artifact-row-spacer { display:block; height:.15rem; width:100%; clear:both; }
        .bb-artifact-title { font-weight:700; color:#1e3a8a; font-size:.83rem; }
        .bb-notification-ok  { color:#166534; font-size:.78rem; margin-top:.2rem; }
        .bb-notification-bad { color:#991b1b; font-size:.78rem; margin-top:.2rem; }
        .bb-muted { color:#64748b; font-size:.76rem; }

        /* Result cards (latest build in right pane) */
        .bb-result { border:1px solid #e2e8f0; border-radius:12px; padding:.75rem .9rem; background:#fff; }
        .bb-result-title { font-size:.95rem; font-weight:800; color:#0f172a; }
        .bb-result-sub { color:#64748b; font-size:.76rem; margin-top:.15rem; }
        .bb-history-empty { padding:.55rem; border-radius:7px; background:#eff6ff; color:#1d4ed8; font-size:.8rem; }

        /* V4.5.16: deterministic normal-flow layout for conversation messages.
           Streamlit's generated flex children must not grow to fill the viewport;
           that was the source of large blank gaps and overlapping build results. */
        .st-key-bb-conversation-scroll,
        .st-key-bb-live-scroll {
            box-sizing: border-box !important;
            min-width: 0 !important;
            width: 100% !important;
        }
        .st-key-bb-conversation-scroll > div,
        .st-key-bb-live-scroll > div {
            min-width: 0 !important;
            width: 100% !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlock"] {
            display: flex !important;
            flex-direction: column !important;
            justify-content: flex-start !important;
            align-content: flex-start !important;
            align-items: stretch !important;
            gap: .35rem !important;
            min-width: 0 !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stVerticalBlock"] > div {
            flex: 0 0 auto !important;
            min-height: 0 !important;
            min-width: 0 !important;
            max-width: 100% !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stChatMessage"] {
            display: flex !important;
            align-items: flex-start !important;
            gap: .65rem !important;
            width: 100% !important;
            min-width: 0 !important;
            max-width: 100% !important;
            margin: .12rem 0 .3rem !important;
            padding: .15rem 0 !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stChatMessageContent"] {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            max-width: 100% !important;
            overflow-wrap: anywhere !important;
            word-break: normal !important;
        }
        .st-key-bb-conversation-scroll [data-testid="stChatMessageContent"] p,
        .st-key-bb-conversation-scroll [data-testid="stChatMessageContent"] li,
        .st-key-bb-conversation-scroll [data-testid="stChatMessageContent"] code {
            overflow-wrap: anywhere !important;
            word-break: normal !important;
        }
        [class*="st-key-bb-chat-result-"] {
            box-sizing: border-box !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            padding: .45rem .65rem !important;
            margin: .3rem 0 .5rem !important;
            border-radius: 10px !important;
            background: #ffffff !important;
        }
        [class*="st-key-bb-chat-result-"] [data-testid="stVerticalBlock"] {
            gap: .25rem !important;
        }
        /* A collapsed sidebar must never be covered by the fixed composer. */
        [data-testid="stChatInput"] {
            box-sizing: border-box !important;
            min-width: 0 !important;
            max-width: calc(100vw - 16px) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def resize_conversation_container(scroll_key: str = "") -> None:
    """Align the composer and auto-follow only when a new chat exchange appears.

    Pane dimensions and scrolling are owned by Streamlit's native fixed-height
    containers and CSS. This helper deliberately does not resize or re-parent
    Streamlit internals, which caused card overlap in earlier revisions.
    """
    import json
    key_json = json.dumps(str(scroll_key))
    components.html(
        f"""
        <script>
        (() => {{
          const parent = window.parent;
          const key = {key_json};
          const doc = parent.document;
          // The keyed shell is the single scroll owner; inner Streamlit
          // wrappers intentionally have overflow:visible and auto height.
          const findScroller = () => doc.querySelector('.st-key-bb-conversation-scroll');
          const alignComposer = () => {{
            const shell = doc.querySelector('.st-key-bb-conversation-scroll');
            const composer = doc.querySelector('[data-testid="stChatInput"]');
            if (!shell || !composer) return;

            // Use the conversation viewport itself, NOT closest(column): in
            // some Streamlit DOM versions that selector resolves to the whole
            // main area, making the composer extend underneath Live Builds.
            const rect = shell.getBoundingClientRect();
            const viewportWidth = Math.max(320, parent.innerWidth || doc.documentElement.clientWidth || 320);
            const pad = 10;
            const left = Math.max(8, Math.min(viewportWidth - 48, rect.left + pad));
            const available = Math.max(220, viewportWidth - left - 12);
            const paneWidth = Math.max(220, rect.width - pad * 2);
            const width = Math.min(paneWidth, available);
            composer.style.setProperty('box-sizing', 'border-box', 'important');
            composer.style.setProperty('left', left + 'px', 'important');
            composer.style.setProperty('right', 'auto', 'important');
            composer.style.setProperty('width', width + 'px', 'important');
            composer.style.setProperty('max-width', width + 'px', 'important');
            composer.style.setProperty('min-width', '0px', 'important');
          }};
          const scrollLatest = () => {{
            const box = findScroller();
            if (!box) return;
            box.scrollTop = box.scrollHeight;
          }};
          const settleAndScroll = () => {{
            let count = 0;
            const tick = () => {{
              alignComposer();
              scrollLatest();
              if (++count < 12) parent.setTimeout(tick, 80);
            }};
            parent.requestAnimationFrame(tick);
          }};
          const setup = () => {{
            alignComposer();
            const shell = doc.querySelector('.st-key-bb-conversation-scroll');
            if (!shell) return;
            // Reset document scroll once when entering the workspace; later
            // scroll activity remains exclusively inside the two pane scrollers.
            if (!parent.__buildbotWorkspaceTopReset) {{
              for (const el of [doc.documentElement, doc.body,
                doc.querySelector('[data-testid="stAppViewContainer"]'),
                doc.querySelector('[data-testid="stMain"]'),
                doc.querySelector('[data-testid="stMainBlockContainer"]')]) {{
                if (el && el.scrollTop) el.scrollTop = 0;
              }}
              if (parent.scrollY) parent.scrollTo({{top: 0, behavior: 'auto'}});
              parent.__buildbotWorkspaceTopReset = true;
            }}
            if (!parent.__buildbotChatScrollObserverInstalled) {{
              parent.__buildbotChatScrollObserverInstalled = true;
              const observer = new parent.MutationObserver(() => alignComposer());
              observer.observe(doc.body, {{subtree:true, childList:true}});
              parent.__buildbotChatScrollObserver = observer;
              parent.addEventListener('resize', alignComposer, {{passive:true}});
              if (parent.ResizeObserver) {{
                const ro = new parent.ResizeObserver(() => parent.requestAnimationFrame(alignComposer));
                const observeLayout = () => {{
                  // Sidebar toggles resize the conversation shell; observing
                  // both makes alignment follow the real rendered geometry.
                  for (const selector of [
                    '.st-key-bb-conversation-scroll',
                    '[data-testid="stAppViewContainer"]',
                    '[data-testid="stMain"]',
                    '[data-testid="stSidebar"]'
                  ]) {{
                    const el = doc.querySelector(selector);
                    if (el) {{ try {{ ro.observe(el); }} catch (_) {{}} }}
                  }}
                }};
                observeLayout();
                parent.__buildbotChatComposerResizeObserver = ro;
              }}
            }}
            if (key && key !== parent.__buildbotLastChatScrollKey) {{
              parent.__buildbotLastChatScrollKey = key;
              settleAndScroll();
            }}
          }};
          let attempt = 0;
          const retry = () => {{
            try {{ setup(); }} catch (_) {{}}
            if (attempt++ < 12 && !doc.querySelector('.st-key-bb-conversation-scroll')) parent.setTimeout(retry, 100);
          }};
          retry();
        }})();
        </script>
        """,
        height=0,
        scrolling=False,
    )


def auto_scroll_to_latest() -> None:
    """Best-effort scroll of the chat viewport only; never scroll the page/live pane."""
    components.html(
        """
        <script>
        (() => {
          const parent = window.parent;
          const run = () => {
            try {
              const doc = parent.document;
              const shell = doc.querySelector('.st-key-bb-conversation-scroll');
              if (!shell) return false;
              // Scroll only the chat pane. Never scroll the page or live pane.
              shell.scrollTop = shell.scrollHeight;
              return true;
            } catch (_) { return false; }
          };
          let n = 0;
          const tick = () => { if (!run() && n++ < 12) parent.setTimeout(tick, 100); };
          parent.requestAnimationFrame(tick);
        })();
        </script>
        """,
        height=0,
        scrolling=False,
    )


def sidebar_header() -> None:
    st.markdown(
        '<div class="bb-brand">'
        '<span class="bb-brand-icon">🤖</span>BuildBot'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="bb-subtitle">Developer build control plane</div>',
        unsafe_allow_html=True,
    )


def hero() -> None:
    st.markdown(
        '<div class="bb-top"><h1>🤖 BuildBot</h1>'
        '<p>Chat-driven builds · Jenkins owns queueing and execution · '
        'BuildBot validates, tracks, stages and notifies.</p>'
        '<span class="bb-pill">4 repos</span>'
        '<span class="bb-pill">main · master · trunk</span>'
        '<span class="bb-pill">Concurrent builds</span>'
        '<span class="bb-pill">Live status</span>'
        '</div>',
        unsafe_allow_html=True,
    )


def _notification_lines(r: BuildRequest) -> None:
    if not r.notification_status:
        return
    for note in r.notification_status:
        css_cls = "bb-notification-ok" if "SENT" in note else "bb-notification-bad"
        icon = "🔔" if "SENT" in note else "⚠️"
        st.markdown(
            f'<div class="{css_cls}">{icon} {html.escape(note)}</div>',
            unsafe_allow_html=True,
        )


def _artifact_downloads(r: BuildRequest, orch, key_prefix: str) -> None:
    """Render download buttons. Only hits Jenkins on first render (cache after)."""
    entries = list(r.artifact_urls or [])
    raw: list[tuple[str, bytes]] = []

    if r.status == "SUCCESS" and r.build_number and not r.artifact_paths and not entries:
        try:
            fresh = orch.jenkins.artifact_entries(r.job, r.build_number)
            if fresh:
                known = {(x.get("relativePath"), x.get("fileName")) for x in entries}
                for item in fresh:
                    if (item.get("relativePath"), item.get("fileName")) not in known:
                        entries.append(item)
            if entries and not r.artifact_paths:
                raw = orch.jenkins.download_artifacts(r.job, r.build_number, entries)
        except Exception as exc:
            st.caption(f"Artifact fetch: {type(exc).__name__}: {str(exc)[:160]}")

    if not r.artifact_paths and not entries:
        return

    st.markdown(
        '<div class="bb-artifact-box">'
        '<div class="bb-artifact-title">📦 Build artifacts</div>'
        '<div class="bb-muted">Download generated files directly from BuildBot.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    # Keep the destination in its own normal-flow block. Previously the path
    # was a tiny inline line between the artifact banner and download buttons,
    # so it could visually sit behind the next Streamlit row at some zoom levels.
    st.markdown(
        f'<div class="bb-sftp"><strong>SFTP destination</strong><br>'
        f'<code>{html.escape(r.sftp_artifact_dir(orch.settings.sftp_artifact_base))}</code>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="bb-artifact-row-spacer"></div>', unsafe_allow_html=True)

    local_downloads: list[tuple[str, bytes]] = []
    if r.artifact_paths:
        for value in r.artifact_paths:
            try:
                p = Path(value)
                local_downloads.append((p.name, p.read_bytes()))
            except OSError:
                continue

    downloads = local_downloads or raw
    if downloads:
        cols = st.columns(min(3, len(downloads)))
        for idx, (name, data) in enumerate(downloads):
            with cols[idx % len(cols)]:
                st.download_button(
                    f"⬇️ {name}", data, file_name=name,
                    key=f"{key_prefix}-dl-{idx}", use_container_width=True,
                )

    if r.build_number and r.status == "SUCCESS":
        if entries:
            cols = st.columns(min(3, len(entries)))
            for idx, item in enumerate(entries):
                url = item.get("url")
                if url:
                    with cols[idx % len(cols)]:
                        st.link_button(
                            f"🔗 {item.get('fileName', 'artifact')}",
                            url, use_container_width=True,
                        )
        try:
            st.link_button(
                "📦 All Jenkins artifacts",
                orch.jenkins.artifact_directory_url(r.job, r.build_number),
                use_container_width=True,
            )
        except Exception:
            pass


def compact_live_card(
    r: BuildRequest, orch, dense: bool = False, show_console: bool = True,
) -> None:
    """Active-build card for the live panel."""
    icon, label, css_name = STATUS.get(r.status, ("⚪", r.status, "error"))
    with st.container(border=True):
        st.markdown(
            f'<div class="bb-live-title">{icon} '
            f'<span class="bb-live-job">{html.escape(r.job)}</span>'
            f' · <code>{html.escape(r.branch)}</code></div>',
            unsafe_allow_html=True,
        )
        extra = f"Build #{r.build_number}" if r.build_number else "Waiting for build number"
        st.markdown(
            f'<div class="bb-live-status bb-live-{css_name}">'
            f'{html.escape(label)} · {html.escape(extra)}</div>',
            unsafe_allow_html=True,
        )

        if r.status == "QUEUED":
            progress_msg = "Jenkins accepted — waiting for an executor."
            if r.abort_requested:
                progress_msg = "Abort requested — waiting for Jenkins to confirm."
        elif r.status == "RUNNING":
            elapsed = max(0, time.time() - r.started_at) if r.started_at else 0
            progress_msg = f"Building · {int(elapsed // 60)}m {int(elapsed % 60):02d}s elapsed"
            estimate = None
            estimate_source = "recent build history"
            # The bundled demo LONG scenario runs for 60 × 2 seconds. Use a
            # configurable 10-minute expectation for long-run demo jobs so ETA
            # remains useful even before a job has historical samples.
            if str(r.scenario or "").upper() in {"LONG", "SLOW", "ABORT_TEST"}:
                try:
                    from app.config import settings
                    estimate = int(getattr(settings, "long_build_expected_seconds", 600) or 600)
                    estimate_source = "long-job expectation"
                except Exception:
                    estimate = 600
                    estimate_source = "long-job expectation"
            if estimate is None:
                try:
                    estimate = orch.store.estimated_duration(r.job, 5)
                except Exception:
                    estimate = None
            if estimate and estimate > elapsed:
                rem = int(estimate - elapsed)
                progress_msg += f" · ETA ~{rem // 60}m {rem % 60:02d}s ({estimate_source})"
            elif estimate:
                over = int(elapsed - estimate)
                progress_msg += f" · ETA overdue by {over // 60}m {over % 60:02d}s; still running"
            else:
                progress_msg += " · ETA unavailable until a comparable build completes"
        else:
            progress_msg = "Processing…"

        if r.status in {"QUEUED", "RUNNING"}:
            st.markdown(
                f'<div class="bb-processing-banner">'
                f'{"🛠️ BUILD IN PROGRESS" if r.status == "RUNNING" else "🔵 QUEUED"}'
                f'<div class="bb-processing-sub">{html.escape(progress_msg)}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            f'<div class="bb-live-current">{html.escape(r.request_id)}</div>',
            unsafe_allow_html=True,
        )

        if r.build_url:
            st.link_button("🔗 Open Jenkins build", r.build_url, use_container_width=True)

        if show_console and r.status == "RUNNING" and r.live_tail:
            st.markdown(
                '<div class="bb-live-sub" style="margin-top:.3rem"><strong>Live console</strong></div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="bb-console">'
                f'{html.escape(chr(10).join(r.live_tail[-12:]))}'
                f'</div>',
                unsafe_allow_html=True,
            )

        if r.status in {"QUEUED", "RUNNING"}:
            if r.abort_requested:
                st.button(
                    "🛑 Abort requested", key=f"live-abort-{r.request_id}",
                    disabled=True, use_container_width=True,
                )
            else:
                if st.button("🛑 Abort / Cancel", key=f"live-abort-{r.request_id}", use_container_width=True):
                    try:
                        orch.abort(r.request_id)
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))


def latest_result_card(r: BuildRequest, orch) -> None:
    """Latest completed build shown in the right pane when no active builds."""
    icon, label, _ = STATUS.get(r.status, ("⚪", r.status, "error"))
    with st.container(border=True):
        st.markdown(
            f'<div class="bb-result-title">{icon} '
            f'Latest · Build #{r.build_number or "?"} {html.escape(label)}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="bb-result-sub">'
            f'{html.escape(r.job)} · branch {html.escape(r.branch)}'
            f'</div>',
            unsafe_allow_html=True,
        )
        if r.status == "SUCCESS":
            st.success("Build completed successfully.")
            _artifact_downloads(r, orch, f"latest-{r.request_id}")
        elif r.status == "FAILURE":
            st.error("Build failed. Review Jenkins console output.")
            if r.failure_tail:
                st.code("\n".join(r.failure_tail[-20:]), language="text")
        elif r.status == "ABORTED":
            st.warning(f"Aborted by: {r.aborter or 'Jenkins / unknown'}")
            if r.failure_tail:
                st.code("\n".join(r.failure_tail[-10:]), language="text")
        elif r.status == "CANCELLED":
            st.info("Queued build was cancelled before Jenkins started it.")
        else:
            st.error(r.error or "BuildBot reported an unexpected error.")
        _notification_lines(r)


def request_card(r: BuildRequest, store, orch, compact: bool = False) -> None:
    """History/detail card."""
    icon, label, _ = STATUS.get(r.status, ("⚪", r.status, "error"))
    with st.container(border=True):
        st.markdown(f"### {icon} Build #{r.build_number or '?'} {html.escape(label)}")
        st.caption(f"{r.job} · {r.branch} · {r.request_id}")
        if r.status == "SUCCESS":
            _artifact_downloads(r, orch, f"history-{r.request_id}")
        elif r.failure_tail:
            st.code("\n".join(r.failure_tail[-25:]), language="text")
        _notification_lines(r)


def _history_artifact_downloads(
    job: str, number: int, jenkins,
    local: BuildRequest | None = None, orch=None, key_prefix: str = "history",
) -> None:
    try:
        entries = jenkins.artifact_entries(job, number)
    except Exception as exc:
        entries = []
        st.caption(f"Artifact lookup: {type(exc).__name__}: {str(exc)[:160]}")

    if entries:
        st.markdown(
            '<div class="bb-artifact-box">'
            '<div class="bb-artifact-title">📦 Build artifacts</div>'
            '<div class="bb-muted">Download generated files from BuildBot.</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        if local is not None and orch is not None:
            st.markdown(
                f'<div class="bb-sftp">SFTP: '
                f'<code>{html.escape(local.sftp_artifact_dir(orch.settings.sftp_artifact_base))}</code>'
                f'</div>',
                unsafe_allow_html=True,
            )
        raw: list[tuple[str, bytes]] = []
        if local is not None and local.artifact_paths:
            for value in local.artifact_paths:
                try:
                    p = Path(value)
                    raw.append((p.name, p.read_bytes()))
                except OSError:
                    pass
        if not raw:
            try:
                raw = jenkins.download_artifacts(job, number, entries)
            except Exception as exc:
                st.caption(f"Artifact download: {type(exc).__name__}: {str(exc)[:160]}")
        if raw:
            cols = st.columns(min(3, len(raw)))
            for idx, (name_or_rel, data) in enumerate(raw):
                name = Path(name_or_rel).name
                with cols[idx % len(cols)]:
                    st.download_button(
                        f"⬇️ {name}", data, file_name=name,
                        key=f"{key_prefix}-dl-{number}-{idx}",
                        use_container_width=True,
                    )
        cols = st.columns(min(3, len(entries)))
        for idx, item in enumerate(entries):
            url = item.get("url")
            if url:
                with cols[idx % len(cols)]:
                    st.link_button(
                        f"🔗 {item.get('fileName', 'artifact')}",
                        url, use_container_width=True,
                    )
    try:
        st.link_button(
            "📦 All Jenkins artifacts",
            jenkins.artifact_directory_url(job, number),
            use_container_width=True,
        )
    except Exception:
        pass


def render_history_table(
    history: list[dict], jenkins=None, job: str = "", store=None, orch=None,
) -> None:
    if not history:
        st.markdown(
            '<div class="bb-history-empty">No Jenkins builds found.</div>',
            unsafe_allow_html=True,
        )
        return
    for item in history:
        result = item.get("result") or ("RUNNING" if item.get("building") else "UNKNOWN")
        icon = STATUS.get(result, ("⚪", result, "error"))[0]
        number = item.get("number", "?")
        st.markdown(f"{icon} **#{number} {html.escape(str(result))}**")
        url = item.get("url")
        local = None
        if store and number != "?":
            for candidate in store.recent(300):
                if candidate.job == job and candidate.build_number == int(number):
                    local = candidate
                    break
        if url:
            c1, c2 = st.columns(2)
            with c1:
                st.link_button("🔗 Jenkins build", url, use_container_width=True)
            if result == "SUCCESS" and jenkins and number != "?":
                _history_artifact_downloads(
                    job, int(number), jenkins, local, orch, f"history-{job}-{number}",
                )
