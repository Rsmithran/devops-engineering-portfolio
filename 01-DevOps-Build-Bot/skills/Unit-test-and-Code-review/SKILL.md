# Unit-test and Code-review

## Description
Do unit tests, code review of new changes, backend QA tests, requirement satisfaction checker, No regression issues, No brokage of existing functionality due to New implemetations.

## Purpose
Use this skill for every BuildBot code change, bug fix, UI/backend change, parser/orchestrator change, notification change, or new implementation before calling the work demo-ready.

## Mandatory workflow
1. **Understand the requirement first**
   - Extract every requested behavior and acceptance criterion.
   - Separate existing functionality from the new change.
   - Identify positive, negative, boundary, concurrency, failure, recovery, and regression scenarios.
   - Do not silently reduce scope or replace a requirement with a simpler interpretation.

2. **Inspect before modifying**
   - Read the relevant source files, tests, configuration, documentation, and recent changelog.
   - Trace the complete path: UI/input → parser/AI → orchestrator → Jenkins/API → storage → notifications/artifacts → UI result.
   - Identify shared state, race conditions, retries, stale state, duplicate requests, and user-visible timing issues.

3. **Review the new code**
   Check for:
   - correctness and requirement satisfaction
   - backwards compatibility
   - regression risk
   - error handling and recovery
   - concurrency/thread safety
   - state synchronization
   - deterministic behavior
   - security/secrets handling
   - maintainability and unnecessary complexity
   - UI state consistency
   - duplicate API calls or slow paths

4. **Run static checks before tests**
   - Python compile/import checks.
   - Parse JSON/YAML/TOML/XML where relevant.
   - Use the repository's configured lint/typecheck commands when available.
   - Do not install dependencies automatically unless explicitly requested.

5. **Run unit and backend QA tests**
   - Run the existing test suite.
   - Add focused regression tests for every new bug fix when practical.
   - Test both success and failure paths.
   - Test malformed input, missing fields, unavailable services, stale Jenkins state, duplicate/concurrent requests, abort/cancel, notification failures, artifact failures, and recovery where relevant.

6. **Requirement satisfaction check**
   Create an explicit matrix:
   - Requirement
   - Implementation location
   - Test covering it
   - Result: PASS / FAIL / NOT RUN
   - Remaining risk or limitation

7. **No-regression gate**
   Do not declare the change demo-ready if:
   - an existing test fails,
   - a previously working flow is broken,
   - a new blocker/regression is introduced,
   - a critical requirement is untested,
   - or a failure is being hidden by a fallback without documenting it.

8. **Browser/UI QA**
   For Streamlit/UI changes, verify the full interaction flow where the environment permits:
   - first-use → chat
   - new build submission
   - queued → running → terminal
   - multiple concurrent builds
   - chat scrolling and auto-scroll
   - live status refresh
   - abort/cancel
   - completed artifacts/downloads
   - history refresh
   - Google Chat/email notification result
   - sidebar collapsed/expanded layout
   - stale/error/retry behavior

9. **Honest test reporting**
   Never claim “fully tested”, “zero bugs”, or “no regression” unless the available evidence supports that statement.
   Clearly distinguish:
   - TESTED locally
   - TESTED with mocks/fakes
   - TESTED in browser
   - NOT RUN because an external dependency/environment was unavailable

## Required final report
Return a concise but complete QA report containing:

### 1. Change summary
What changed and why.

### 2. Files changed
List exact files and purpose.

### 3. Test commands
List every command actually executed.

### 4. Results
For each check: PASS / FAIL / NOT RUN, with important failure output.

### 5. Requirement matrix
Map every requested requirement to implementation and test evidence.

### 6. Regression review
State which existing flows were explicitly checked.

### 7. Negative scenarios
List the negative/failure scenarios tested and their result.

### 8. Remaining limitations
Only genuine environment/tool limitations; do not hide them.

### 9. Demo readiness
Use only one of:
- **READY** — all critical checks passed and no known blocker.
- **READY WITH LIMITATION** — no known blocker, but a stated environment limitation remains.
- **NOT READY** — blocker/regression/critical failure remains.

## Invocation
This `.md` file is a review/test contract, not itself an executable test runner.

When giving the next prompt, explicitly invoke it with wording such as:

> **Use the `Unit-test and Code-review` skill. Review the requested changes, run all relevant unit/backend QA tests, check requirement satisfaction, test positive/negative/regression scenarios, and do not declare READY if any blocker or regression remains.**

For BuildBot, the executable test runner remains:

```powershell
.\.venv\Scripts\python.exe .\tools\auto_test.py .
```

and the complete pytest suite can be run with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
