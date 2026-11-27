# BuildBot V4.5.11 — Workspace scroll-position fix

## Why V4.5.10 could still look unchanged
The chat composer is fixed to the viewport, but the overall Streamlit document could retain a vertical scroll offset after the first-use screen reruns. That can leave the pane headers and conversation content above the viewport while the composer remains visible. The earlier pane sizing code did not explicitly make the workspace document stop scrolling.

## Targeted change
- `app/ui.py`: when the chat workspace exists, lock document/root scrolling, reset the document scroll position to the top, and leave scrolling to the existing `bb-conversation-scroll` and `bb-live-scroll` containers. The fixed composer remains aligned using the actual chat column.
- `app/main.py`: update the visible application version to 4.5.11 so the running copy can be identified.
- No changes to Jenkins integration, credentials, repository mappings, notification logic, artifacts, or database schema.

## Apply safely on Windows
1. Stop the running Streamlit terminal with `Ctrl+C`.
2. Back up the working folder.
3. Extract this patch to a temporary folder and copy `app\ui.py` and `app\main.py` into the same paths in the project that you actually launch.
4. From that project root, run:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe -m streamlit run .\app\main.py
   ```
5. Confirm the browser tab title says `BuildBot 4.5.11`. If it still says 4.5.9, the old process or a different project folder is still running.
6. Click Validate & open BuildBot. The page itself should remain at the top, headers should remain visible, and only the chat history and Live Builds containers should scroll independently.

## QA performed in packaging environment
- Python compilation: passed.
- Automated tests: 73 passed.
- Browser/Windows/Jenkins end-to-end execution is not available in the packaging environment; validate the above smoke test locally before the demo.
