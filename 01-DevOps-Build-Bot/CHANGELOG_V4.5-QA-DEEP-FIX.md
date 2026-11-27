# BuildBot V4.5 — Deep QA / Demo Stabilization

## Scope
This release is based on the September 2026 challenge specification. Core Level-1 behavior remains the priority: local Jenkins, structured build intent, trusted repository/job validation, Jenkins REST trigger + queue/build polling, chat result, terminal Google Chat notification, and reliable artifacts. Level-2 behavior remains supported for live status, failure handling, artifact staging, multiple jobs, and history.

## P0 fixes
- Prevent incorrect Jenkins-build correlation when concurrent requests have incomplete parameter metadata.
- Keep local active state authoritative until Jenkins reconciliation proves terminal state; transient Jenkins API failures no longer silently erase state.
- Show live `BUILD IN PROGRESS` state inside the conversation for every tracked request.
- Show real BuildBot artifact downloads in terminal chat results when staged by the finalizer.
- Keep multiple active cards stable by creation order; console is limited to the newest active build.
- Increase top-page spacing so headings are not hidden by the browser/Streamlit chrome.

## P1 fixes
- Local Ollama is used as a fallback extractor for natural-language build requests that the deterministic parser cannot extract. Explicit URL/branch requests stay deterministic and fast.
- Added regression tests for failure/long scenarios and strict Jenkins correlation.

## Optional QA/demo extension
Optional environment-specific long-running QA jobs are not included in this public portfolio package. Create equivalent jobs in a Jenkins instance you own if you want to demonstrate long-running success/failure scenarios.

## Validation
Run `python -m compileall -q app` and `pytest -q`. Jenkins/GitHub/Google Chat are environment-dependent and must be smoke-tested on the Windows demo machine.
