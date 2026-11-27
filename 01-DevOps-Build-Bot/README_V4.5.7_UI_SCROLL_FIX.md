# BuildBot V4.5.7 UI scroll hotfix

## Scope
Fixes the startup `ImportError` for `auto_scroll_to_latest` and restores the independent chat scroll region with event-driven scrolling. The live build panel retains its own scrollable list and shares the same SQLite-backed request state as chat.

## Changed files
- `app/ui.py`: defines `auto_scroll_to_latest()` and `resize_conversation_container()` as actual functions; resizes chat scroll region and scrolls only when the main app detects a new exchange or meaningful status/build-number change.
- `app/main.py`: invokes the resize helper during conversation fragment rendering. No Jenkins, parser, artifact, notification, or orchestration behavior changed.

## Install
1. Stop Streamlit with Ctrl+C.
2. Back up the current project folder.
3. Extract this ZIP into a separate folder first and compare/merge, or replace the project files after backing up.
4. Keep your existing `.env` file. It is intentionally not included in this ZIP because it contains machine-specific credentials/settings.
5. Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py
```

## Expected UI behavior
- First-use screen -> chat workspace no longer fails at import.
- Chat conversation scrolls independently of the live-build pane.
- A new message or meaningful build-state change scrolls chat to the latest exchange.
- Periodic console polling alone does not intentionally force chat to the bottom.
- Multiple active builds remain visible in the separate live pane scroll region.

## QA run in patch workspace
`python -m pytest -q`: 63 passed.
`python -m compileall -q app tests tools`: passed.
A browser + local Jenkins end-to-end run was not available in the patch environment; perform the final local smoke test after installation.
