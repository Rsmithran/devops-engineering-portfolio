# BuildBot V4.5.7 — Independent Pane Scroll Fix

## Scope
Targeted UI-only fix for the chat and Live builds panes sharing the page scrollbar.

## Changes
- `app/main.py`: wrapped the complete Live builds content in its own native Streamlit scroll container (`bb-live-scroll`). All active builds use one right-pane scroller rather than a nested scroller for secondary jobs.
- `app/ui.py`: both chat and live containers are resized independently to viewport height; both use contained overscroll; pane headers are sticky.
- `tests/test_independent_pane_scrolling.py`: regression checks for independent containers, contained scrolling, sticky headers, and resize logic.
- Updated previous UI source-structure tests to match the new single live-pane scroll region.

## Apply
1. Back up your current working folder and `.env`.
2. Extract this ZIP into a separate folder or merge its `app/` and `tests/` directories into your project. Keep your existing `.env`, SQLite database, and Jenkins configuration.
3. From the project root:
   `.\.venv\Scripts\python.exe -m pytest -q`
   `.\.venv\Scripts\python.exe -m streamlit run .\app\main.py`

## Expected UI
- Build control center header remains sticky.
- Chat conversation scrolls inside the left workspace.
- Live builds header remains sticky.
- All active builds scroll inside the right workspace.
- Wheel scrolling inside one pane should not scroll the other pane or the whole page.

## QA
Automated tests: 66 passed. Python compile check passed.
Browser-level Chrome + local Jenkins validation still needs to be run on the user's Windows machine; this archive does not claim a live browser session was run here.
