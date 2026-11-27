# Auto Test & Code Review Skill

## Purpose
Use this skill whenever BuildBot receives a request to review or test a local folder, repository, source file, or generated code.

The goal is to produce a reproducible, evidence-based test report rather than claiming that arbitrary code is "fully tested".

## Required workflow
1. Inspect the supplied path and identify the project/file structure.
2. Detect the language/build system from files such as `pyproject.toml`, `pytest.ini`, `package.json`, `*.csproj`, `pom.xml`, `build.gradle`, `go.mod`, `Cargo.toml`, `CMakeLists.txt`, and PowerShell modules.
3. Run safe static checks first:
   - Python: compile/import syntax checks.
   - JSON/YAML/TOML/XML: parse files where practical.
   - JavaScript/TypeScript: use the repository's configured lint/typecheck/test scripts when present.
   - .NET/Java/Go/Rust: use the native test/build commands already configured by the project.
4. Run existing unit/integration tests without installing dependencies automatically.
5. If tests do not exist, report that fact and create a minimal test plan or tests only when the user explicitly asks for generated tests.
6. Never claim coverage or a successful test run without command output proving it.
7. Never silently change source code while reviewing. Proposed fixes must be separated from test execution.
8. For unknown project types, perform structural/static inspection and report that a native test runner was not identified.

## Supported request language
Treat these as build/test intent where appropriate:
- test, test this, run tests, unit test, verify, validate, check, review, inspect, smoke test, regression test
- build, trigger, start, run, launch, execute, compile, package
- status, history
- abort, cancel, stop, terminate

## Output format
Return:
- Project detected
- Files/configuration inspected
- Commands executed
- PASS / FAIL / NOT RUN for each check
- Important failure snippets
- Test coverage limitations
- Recommended next action

## Safety
The skill is a best-effort polyglot test runner. "Any folder/file structure" does not mean every language or toolchain can be executed automatically. Unknown or unsafe projects must be reported as NOT RUN instead of guessed.
