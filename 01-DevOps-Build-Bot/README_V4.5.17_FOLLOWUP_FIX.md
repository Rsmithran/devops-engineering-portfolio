# BuildBot V4.5.17 — SFTP, compact headers, ETA and refresh restore

## Changes
- Makes the SFTP destination a full-width, wrapping block with spacing before artifact download controls.
- Shortens both workspace subtitles and gives the conversation column more width (2.55:1 instead of 2.2:1).
- Persists chat messages and workspace mode in the existing SQLite database so refreshing the browser restores the conversation. Active build state remains in the existing builds table and the live panel continues to reconcile with Jenkins.
- Shows ETA for LONG/SLOW/ABORT_TEST scenarios using `BUILDBOT_LONG_BUILD_EXPECTED_SECONDS` (default 600 seconds). Other builds use recent terminal durations when available; when the estimate is exceeded, UI explicitly says it is overdue rather than claiming it is nearly complete.
- Adds focused regression tests; no Jenkins trigger, repository mapping, notification or artifact download execution flow was changed.

## Apply
1. Stop Streamlit (`Ctrl+C`).
2. Back up your current project folder and `.env`.
3. Extract the patch ZIP into the project root, preserving folder structure.
4. Optionally add `BUILDBOT_LONG_BUILD_EXPECTED_SECONDS=600` to `.env` (default is already 600).
5. Run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py
```

6. Hard-refresh Chrome (`Ctrl+F5`). Verify the SFTP path remains visible above download buttons, headers are shorter, a LONG build shows ETA, and a refresh restores chat plus live build status.

## QA
- `python -m compileall -q app tests`: PASS
- `pytest -q`: 83 passed
- Browser/Jenkins end-to-end was not executed in this build environment; perform the short UI smoke test above against your local Jenkins.
