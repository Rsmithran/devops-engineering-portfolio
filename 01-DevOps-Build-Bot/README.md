# BuildBot — Chat-Driven Jenkins Build Orchestrator

BuildBot is a Python and Streamlit application that turns natural-language build requests into validated Jenkins build operations. It provides a chat interface, trusted repository-to-job mapping, Jenkins REST integration, live build status, artifact staging, request history, and optional notifications.

> **Portfolio/demo project:** This repository uses generic example configuration. Connect it only to Jenkins jobs and repositories that you own or are authorized to use. Do not commit `.env`, credentials, webhook URLs, private certificates, build artifacts, or runtime databases.

## Highlights

- Streamlit chat interface for build, status, history, and abort workflows.
- Deterministic parsing and validation of GitHub repository and branch requests.
- Trusted registry maps approved repositories and branches to Jenkins jobs; the language model does not choose a Jenkins job.
- Jenkins REST API integration for queueing, polling, console output, and build status reconciliation.
- SQLite-backed request history and state tracking.
- Local artifact staging and download support.
- Optional Ollama fallback for natural-language extraction.
- Optional Google Chat and email notifications.
- Automated unit and regression tests.

## Technology Stack

Python, Streamlit, Jenkins REST API, GitHub, SQLite, Requests, python-dotenv, pytest, and optional Ollama.

## Repository Layout

```text
app/                 Application UI, orchestration, parsing, storage
app/jenkins/         Jenkins API client
app/notifications/   Optional email and chat notifications
config/              Trusted repository/job definitions
jenkins/             Optional demo repository and Jenkins job setup scripts
tests/               Unit and regression tests
tools/               Local test helper
skills/              Project-specific review/test guidance
docs/               Architecture and design notes
```

## Requirements

- Python 3.10 or newer
- A Jenkins instance and jobs you are authorized to trigger (for live build workflows)
- Optional: local Ollama instance for model-assisted extraction

## Windows Setup

1. Clone this repository.
2. Create and activate a virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Create your local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Edit `.env` with your own test Jenkins URL and credentials. Keep `.env` local; it is ignored by Git.
6. Review `config/build_definitions.json` and replace the example repositories/jobs with repositories and Jenkins jobs you control.
7. Start the app:

   ```powershell
   streamlit run app/main.py
   ```

## Run Tests

```powershell
python -m pytest -q
```

The tests use mocks/fakes for external services where applicable. A successful unit-test run does not by itself verify connectivity to a live Jenkins server, Ollama instance, SFTP server, or notification provider.

## Jenkins and Demo Configuration

The `config/build_definitions.json` file is the trusted allowlist connecting repository URLs and branches to Jenkins job names. Update it for your own demo environment before triggering builds.

The scripts under `jenkins/` are optional provisioning examples. Read them before execution: they use the GitHub CLI and Jenkins credentials supplied through environment variables, and can create or update GitHub repositories and Jenkins jobs.

## Security Notes

- Never commit `.env` or real credentials.
- Use a dedicated low-privilege Jenkins account/token for testing.
- Use repositories and Jenkins jobs you own or are explicitly authorized to operate.
- Do not expose the Streamlit application publicly without authentication, authorization, network controls, and appropriate audit logging.
- Review all configuration and scripts before connecting to real infrastructure.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the high-level flow.

## License

No license is currently provided. All rights reserved unless a license is added by the repository owner.
