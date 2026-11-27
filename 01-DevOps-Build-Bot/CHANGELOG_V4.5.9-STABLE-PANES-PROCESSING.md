# BuildBot V4.5.9 — Stable pane scrolling and processing feedback

## Changes
- Resizes Streamlit's actual `stVerticalBlockBorderWrapper` scroller rather than only changing the keyed outer shell.
- Gives each pane one scroll owner: outer shell clips overflow; inner native wrapper scrolls.
- Removes `scrollIntoView()` from chat auto-scroll so the browser document is not pulled around; only the conversation scroller's `scrollTop` changes.
- Installs one resize listener/ResizeObserver per parent document to avoid duplicated observers across fragment reruns.
- Shows a fixed, non-layout-shifting “Processing your request…” notice while a submitted prompt is handled, then clears it.
- No intended changes to parser, Jenkins, orchestrator, artifacts, persistence, or notification delivery.

## Validation
- Run `python -m pytest -q`.
- Run `python -m compileall -q app tests tools`.
- Browser smoke test required: scroll chat independently, scroll live builds independently, resize viewport, submit greeting/status/build, verify processing notice does not push content, verify live polling does not steal scroll.
