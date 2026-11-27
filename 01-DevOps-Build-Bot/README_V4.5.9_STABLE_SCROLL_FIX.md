# BuildBot V4.5.9 — Stable scrolling + processing feedback

## What changed
- The keyed Streamlit pane is now a clipped sizing shell; the inner `stVerticalBlockBorderWrapper` is the only vertical scroll owner for each pane.
- Both panes are sized at the native scroller level to avoid a fixed 800/650 px inner viewport nested inside a separately resized outer shell.
- Chat auto-scroll sets `scrollTop` on the chat scroller only. It no longer uses `scrollIntoView()`, which can move the whole page.
- A single parent-window resize listener/ResizeObserver is installed across fragment reruns.
- Submitted prompts display a fixed `Processing your request…` notice that does not insert content into the layout and is cleared after the response.
- Jenkins, parsing, storage, artifact staging, notifications, and build orchestration are not intentionally changed.

## Recommended safe update
1. Back up your current working folder and `.env`.
2. From this package, copy `app/main.py` and `app/ui.py` into your existing project.
3. Copy the updated tests and changelog if you want the QA artifacts. Do not replace `.env` or `buildbot_state.db`.
4. Run from your existing project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py
```

## Manual browser QA checklist
- Scroll chat: the Live builds pane must not move.
- Scroll Live builds: the chat must not move.
- Scroll each pane to its bottom and top; there should be only one scrollbar inside each pane.
- Resize browser / collapse sidebar; each pane should remain independently scrollable.
- Submit a greeting/status question: fixed Processing notice appears briefly, then the response is shown without a layout row being inserted.
- Submit a build: notice appears during validation/submission; queued/running/terminal updates continue through the existing fragments.
- Wait through several live polling cycles: no forced page jump and no scroll theft from routine polling.

## Validation performed in the package environment
- `python -m compileall -q app tests tools` — PASS
- `python -m pytest -q` — 69 passed
- `python tools/auto_test.py .` — Python syntax PASS, pytest PASS; Pester not run because PowerShell tests are not configured.

A real Chrome + local Jenkins smoke test must still be completed on the target Windows machine; automated tests cannot prove browser layout behavior.
