# BuildBot V4.5.6 — Chat / Live / Multi-Branch hardening

# BuildBot V4.5 Demo Notes

BuildBot is a local Jenkins chat-driven hotfix prototype. The challenge requires local Jenkins, local Ollama, Google Chat/email notifications, trusted repository validation, Jenkins REST triggering and polling, and a working demo. filecite references are not embedded in project files.

## Start
```powershell
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py
```

## Test
```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe .\tools\auto_test.py .
```

## Optional 30-minute Jenkins QA jobs
```powershell
.\qa\create_long_running_jenkins_views.ps1
```
Use these only as isolated Jenkins QA/demo jobs; they do not alter the four trusted BuildBot mappings.
