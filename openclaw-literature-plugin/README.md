# OpenClaw Literature Plugin

This plugin registers literature research tools backed by the FastAPI service in this repository.

Set the backend URL before starting OpenClaw:

```powershell
$env:LITERATURE_BACKEND_URL='http://127.0.0.1:8000'
```

Exposed tools:

- `literature_search`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`
