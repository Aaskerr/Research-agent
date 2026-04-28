# Research Agent

This repository implements an MVP for an OpenClaw-based literature research agent.

The first implementation focuses on a maintainable backend and a thin OpenClaw plugin:

- FastAPI backend for search, ranking, summarization, synthesis, and export.
- Modular source clients for OpenAlex, Semantic Scholar, and arXiv.
- In-memory repository for MVP development.
- OpenClaw plugin skeleton exposing `literature_*` tools.
- `uv` based Python environment and package management.

## Start the Backend

Create or refresh the virtual environment:

```powershell
$env:UV_CACHE_DIR='.uv-cache'
uv venv
uv sync
```

Run the backend:

```powershell
$env:UV_CACHE_DIR='.uv-cache'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

If Windows permissions block `.uv-cache`, use another workspace-local cache path:

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

Try a search:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"multi-agent RAG for medical question answering","year_from":2021,"year_to":2026,"sources":["openalex","semantic_scholar","arxiv"],"limit":20}'
```

For offline smoke testing, enable the deterministic demo source:

```powershell
$env:APP_ENABLE_DEMO_SOURCE='true'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

Then call `/v1/search` with `"sources":["demo"]`.

## Connect the Backend to OpenClaw

If you do not have any running OpenClaw instance yet, use the flow below.

### 1. Install OpenClaw

The official docs currently recommend either the installer script or a global npm install.

If you already manage Node yourself:

```powershell
npm install -g openclaw@latest
openclaw --version
```

If you want the official Windows PowerShell installer instead:

```powershell
iwr -useb https://openclaw.ai/install.ps1 | iex
```

Official references:

- Install: https://docs.openclaw.ai/install
- Quick start: https://docs.openclaw.ai/

### 2. Initialize a Local Gateway

The easiest setup is a local Gateway with the dashboard enabled:

```powershell
openclaw onboard --mode local
```

If you want OpenClaw to install and manage the Gateway as a background service:

```powershell
openclaw onboard --install-daemon
```

Useful checks:

```powershell
openclaw doctor
openclaw gateway status
```

According to the current OpenClaw docs, the local dashboard default is:

```text
http://127.0.0.1:18789/
```

### 3. Install This Repository's Plugin into OpenClaw

From the repository root, install the local plugin:

```powershell
openclaw plugins install .\openclaw-literature-plugin
```

Then restart the Gateway so the plugin is loaded:

```powershell
openclaw gateway restart
```

If you are running the Gateway in the foreground instead of as a managed service, you can stop it and start it again with:

```powershell
openclaw gateway
```

Official reference:

- Plugins: https://docs.openclaw.ai/plugins

### 4. Configure OpenClaw to Use This Backend

OpenClaw reads config from:

```text
~/.openclaw/openclaw.json
```

Use `openclaw.config.example.json` in this repository as your starting point. At minimum, make sure your config enables the `literature` plugin entry and points it at the backend:

```json
{
  "plugins": {
    "entries": {
      "literature": {
        "enabled": true,
        "config": {
          "backendUrl": "http://127.0.0.1:8000"
        }
      }
    }
  }
}
```

The plugin also reads this environment variable:

```powershell
$env:LITERATURE_BACKEND_URL='http://127.0.0.1:8000'
```

If OpenClaw and the backend run on the same machine, the default `http://127.0.0.1:8000` is usually enough.

### 5. Start Both Sides

Terminal 1: backend

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

Terminal 2: OpenClaw Gateway

```powershell
openclaw gateway
```

Terminal 3: open the dashboard

```powershell
openclaw dashboard
```

### 6. Verify the Tool Connection

First confirm the backend health endpoint:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

Then in the OpenClaw dashboard, ask something like:

```text
Find papers from 2021 to 2026 about multi-agent RAG for medical question answering, then export the results as Markdown.
```

If the plugin is loaded correctly, OpenClaw should call:

- `literature_search`
- `literature_export`

### 7. Common Local Setup Pattern

For local development, the simplest reliable setup is:

```text
This repository backend -> http://127.0.0.1:8000
OpenClaw Gateway       -> http://127.0.0.1:18789
OpenClaw dashboard     -> http://127.0.0.1:18789/
```

## OpenClaw Plugin

The plugin skeleton lives in `openclaw-literature-plugin/`.

Use `openclaw.config.example.json` as the starting point for a restricted literature agent configuration. The plugin expects the backend at `LITERATURE_BACKEND_URL`, defaulting to `http://127.0.0.1:8000`.

The plugin currently exposes:

- `literature_search`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`

## Project Documents

- `PROJECT.md`: full implementation plan.
- `PROCESS.md`: implementation progress, completed work, and remaining work.
- `README-cn.md`: Chinese setup and usage guide.
