# BuildBot Architecture

```text
Developer
   |
   v
Streamlit Chat UI
   |
   +--> deterministic parser -----> trusted registry (repo/branch -> Jenkins job)
   |                                  |
   |                                  v
   |                             Jenkins REST API
   |                                  |
   |                         queue -> build -> console
   |                                  |
   +<------ SQLite state <-------------+
   |             |
   |             +--> artifact staging / direct download
   |             +--> Google Chat / Email terminal notification
   |
   +--> local Ollama fallback for natural-language extraction
```

Jenkins remains authoritative for queueing and execution. BuildBot stores request state and reconciles it repeatedly. The repository/job mapping is trusted configuration; the model never chooses a Jenkins job.
