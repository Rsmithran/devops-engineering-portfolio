# BuildBot V4.5.10 — First-use Chat Layout Fix

## Symptoms addressed
- First-use validation opens chat but the first exchange can appear separated by a large empty vertical gap.
- Chat composer width does not match the conversation column after sidebar collapse/expand.
- Initial seeded build messages can be missed if Streamlit finishes rendering after the first scroll attempt.

## Changes
- `app/ui.py`: forces messages to stack naturally from the top; gives them predictable spacing; dynamically aligns the fixed composer to the actual conversation column; retries auto-scroll briefly while changing only the chat's native scroll surface.
- `app/main.py`: resets the conversation signature when the first-use seed is added so the first render treats it as a new exchange and scrolls it into view.
- `tests/test_ui_layout.py`: regression checks for natural message flow and dynamic composer alignment.

## Safe apply
1. Back up the working project folder and stop Streamlit with Ctrl+C.
2. Extract the patch ZIP into a temporary folder.
3. Copy `app/main.py` and `app/ui.py` into the same paths in your project. Copy the updated tests if you want to run the UI regression tests.
4. Preserve `.env`, `buildbot_state.db`, `config/build_definitions.json`, Jenkins jobs, and credentials.
5. Run: `\.venv\Scripts\python.exe -m pytest -q`
6. Restart: `\.venv\Scripts\python.exe -m streamlit run .\app\main.py`

## QA
Python compilation passed. Automated suite: **71 passed** in the packaging environment. A live Chrome + local Jenkins end-to-end test was not available in this environment and should be confirmed on the target Windows machine.
