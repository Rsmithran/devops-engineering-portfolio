# BuildBot V4.5.15 — responsive composer alignment

## What changed
- `app/main.py`: removed the fixed-height argument from the chat and live Streamlit containers. They now render content naturally inside separate keyed shells.
- `app/ui.py`: composer width/left are measured from the actual chat viewport (not Streamlit’s potentially broad outer column), clamped to the browser viewport, and re-aligned by observing the chat shell, app, and sidebar as their geometry changes. Each keyed shell (`bb-conversation-scroll`, `bb-live-scroll`) is the only vertical scroll owner. Nested Streamlit wrappers have natural height and `overflow: visible`; chat auto-follow targets only the chat shell.
- Jenkins orchestration, repository mapping, artifact staging/download, notifications, and database schema were not changed.

## Install safely on Windows
1. Stop Streamlit (`Ctrl+C`).
2. Back up the current project folder.
3. Copy the two files in `app/` from the patch ZIP over the same files in the existing project. Do not replace `.env`, `config/build_definitions.json`, or the database.
4. From the existing project root, run:
   ```powershell
   .\.venv\Scripts\python.exe -m compileall -q app
   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe -m streamlit run .\app\main.py
   ```
5. In the browser, hard refresh with `Ctrl+F5`.

## Smoke-test the visible behavior
- Chat conversation has its own vertical scrollbar; scrolling it does not move Live Builds.
- Live Builds has its own vertical scrollbar; scrolling it does not move chat.
- Send `Hi`; latest answer should follow the new exchange.
- Start a build; the chat auto-follows only when the new exchange arrives, not on every two-second Jenkins poll.
- Collapse/expand the sidebar and verify the composer follows the chat column width.
- Run two builds and scroll each pane independently.

## QA evidence and limitations
- Python compileall passed.
- Automated tests: 76 passed.
- This environment cannot run the user's Windows Chrome + Streamlit browser session or Jenkins instance. The UI still needs the smoke-test above before claiming browser-level verification.


## Specific sidebar-width fix
The fixed composer now measures `.st-key-bb-conversation-scroll` directly. It does not use `closest([data-testid="column"])`, which can resolve to the full main area in some Streamlit DOM layouts. Width is clamped to the available viewport, and a ResizeObserver watches the conversation shell and sidebar so expand/collapse updates the composer position.
