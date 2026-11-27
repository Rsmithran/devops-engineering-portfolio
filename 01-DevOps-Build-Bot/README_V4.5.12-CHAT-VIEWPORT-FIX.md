# BuildBot V4.5.12 — chat spacing, auto-follow, and responsive composer

## Fixes
- Prevent short conversations and nested artifact controls from being distributed through the full-height pane; content now uses natural-height flex items and a compact vertical gap.
- Keep chat and Live Builds as separate native Streamlit scroll regions.
- Install one parent-document observer that recalculates pane/composer geometry on resize and layout changes.
- Scroll the conversation to the latest exchange when the message signature changes, including first-use seed messages. Jenkins status polling alone does not change the signature and will not pull the user away from older messages.
- Reset document-level scroll once when the chat workspace first appears; pane scroll positions remain independent.
- Align the fixed composer to the actual chat column, including sidebar collapse/expand and window resizing.

## Files changed
- `app/ui.py`
- `app/main.py`
- regression tests in `tests/test_independent_pane_scrolling.py`, `tests/test_ui_layout.py`, `tests/test_workspace_document_scroll_lock.py`, and new `tests/test_chat_layout_v4512.py`.

No Jenkins API, credentials, repository mapping, notification, artifact staging, or database code was changed.

## Run locally (PowerShell)
```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py
```

## Smoke-test checklist
1. Validate a repository and enter the chat; confirm the seeded request and response are visible without manually scrolling.
2. Submit `hello`; confirm user and assistant messages remain adjacent.
3. Submit a build; confirm the newest request scrolls into view and the Live Builds pane updates independently.
4. Scroll up in chat; wait for Jenkins polling; confirm polling does not steal the chat scroll position.
5. Collapse/expand the sidebar and resize the browser; confirm the composer spans the chat column and never overlaps Live Builds.
6. Scroll Live Builds independently; chat position should remain unchanged.

Automated tests can validate source-level invariants but cannot replace a browser smoke test against the installed Streamlit version.
