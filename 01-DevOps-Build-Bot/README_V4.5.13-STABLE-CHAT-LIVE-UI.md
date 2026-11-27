# BuildBot V4.5.13 — stable chat/live pane layout

## What changed
- Removed the custom JavaScript that repeatedly resized Streamlit's internal pane wrappers. The prior implementation could fight Streamlit's own layout updates and cause overlapping live cards/text.
- Kept chat and live builds in separate native fixed-height Streamlit containers, each with its own vertical scrollbar.
- Removed nested flex rules on the inner scroll content that could distribute children or create overlapping/gapped cards.
- Kept headers in normal layout flow above their scroll panes.
- Kept the composer responsive to the real chat column width and sidebar resize.
- Auto-follow is keyed to a new conversation exchange, retries after rendering, and scrolls only the chat pane. Jenkins polling does not change the chat-scroll key.
- No Jenkins, notification, registry, storage, or artifact execution logic was changed.

## Apply
1. Stop Streamlit with Ctrl+C.
2. Back up the existing working folder.
3. Copy `app/main.py` and `app/ui.py` from the UI patch into the same paths in the project.
4. Run `python -m pytest -q` using the project's virtual environment.
5. Start Streamlit and smoke-test greeting, build request, multi-build queue, sidebar collapse/expand, independent scrolling, and artifact downloads.

## Validation
The package's Python compilation and automated pytest suite were run in the packaging environment. Browser-specific Chrome/Windows/Jenkins interactive validation was not available here; run the smoke tests above before using it for a live demo.
