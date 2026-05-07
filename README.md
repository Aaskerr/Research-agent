# Research Agent

This repository implements an MVP for an OpenClaw-based literature research agent.

The first implementation focuses on a maintainable backend and a thin OpenClaw plugin:

- FastAPI backend for search, ranking, summarization, synthesis, and export.
- Modular source clients for OpenAlex, Semantic Scholar, and arXiv.
- In-memory repository for MVP development.
- OpenClaw plugin skeleton exposing `literature_*` tools.
- `uv` based Python environment and package management.

## How to Start the Project

There are three practical ways to run this repository:

1. Start only the backend.
2. Start the backend plus a local non-Docker OpenClaw Gateway.
3. Start the full Docker stack: backend, PostgreSQL, GROBID, Redis, Celery, and OpenClaw.

If you only want to develop or test backend APIs, start with option 1.
If you want to exercise `literature_*` tools through OpenClaw, use option 2 or 3.

## Option 1: Start Only the Backend

### 1. Create or refresh the local Python environment

This project uses `uv`, not Conda.

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv venv
uv sync
```

If `.uv-cache2` already exists, you can reuse it.

### 2. Start the FastAPI backend

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

Backend address:

```text
http://127.0.0.1:8000
```

### 3. Verify that the backend is healthy

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

Expected result:

```json
{"status":"ok"}
```

### 4. Run a few direct API checks

Create a plan:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/plan `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"Find recent multi-agent RAG papers for medical question answering","limit":10}'
```

Run a search:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"multi-agent RAG for medical question answering","year_from":2021,"year_to":2026,"sources":["openalex","semantic_scholar","arxiv"],"limit":20}'
```

### 5. Offline smoke testing

If you do not want to hit real scholarly APIs yet, enable the deterministic demo source:

```powershell
$env:APP_ENABLE_DEMO_SOURCE='true'
$env:CELERY_TASK_ALWAYS_EAGER='true'
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

Then call:

- `/v1/search` with `"sources":["demo"]`
- `/v1/enrich`
- `/v1/ingest-pdf`
- `/v1/projects`
- `/v1/tracking`

Notes:

- `CELERY_TASK_ALWAYS_EAGER='true'` makes tracking tasks run inline without Redis.
- This is the easiest path for backend development on Windows.

## Option 2: Start Local OpenClaw Plus the Local Backend

Use this option if you want OpenClaw running on your machine instead of in Docker.

### 1. Start the backend first

Use the commands from Option 1.

### 2. Install OpenClaw

If you already manage Node:

```powershell
npm install -g openclaw@latest
openclaw --version
```

Or use the official PowerShell installer:

```powershell
iwr -useb https://openclaw.ai/install.ps1 | iex
```

Official references:

- Install: https://docs.openclaw.ai/install
- Quick start: https://docs.openclaw.ai/

### 3. Initialize a local Gateway

```powershell
openclaw onboard --mode local
```

If you want OpenClaw to manage a background service:

```powershell
openclaw onboard --install-daemon
```

Useful checks:

```powershell
openclaw doctor
openclaw gateway status
```

### 4. Install this repository's plugin

From the repository root:

```powershell
openclaw plugins install .\openclaw-literature-plugin
```

Restart the Gateway:

```powershell
openclaw gateway restart
```

If you run the Gateway in the foreground:

```powershell
openclaw gateway
```

### 5. Point OpenClaw at this backend

OpenClaw reads config from:

```text
~/.openclaw/openclaw.json
```

Use `openclaw.config.example.json` as the starting point. At minimum:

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

### 6. Start both sides

Terminal 1: backend

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2: OpenClaw Gateway

```powershell
openclaw gateway
```

Terminal 3: dashboard

```powershell
openclaw dashboard
```

### 7. Verify the tool connection

First confirm backend health:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

Then in the OpenClaw dashboard, ask something like:

```text
Find papers from 2021 to 2026 about multi-agent RAG for medical question answering, then export the results as Markdown.
```

If the plugin is loaded correctly, OpenClaw should be able to call:

- `literature_search`
- `literature_export`

Notes:

- The local non-Docker path is simpler to reason about when debugging backend behavior.
- If you only want to validate backend logic, test the HTTP APIs first before debugging OpenClaw.

## Option 3: Start the Full Docker Stack

This is the recommended setup if you want PostgreSQL, pgvector-related storage, Redis, Celery, and the OpenClaw Gateway in one stack.

### Docker Gateway Setup

This setup follows the official Docker installation guide:

- https://docs.openclaw.ai/zh-CN/install/docker

This repository builds `openclaw-gateway` from the official image currently referenced by `Dockerfile.openclaw`:

```text
ghcr.io/openclaw/openclaw@sha256:1e6e1b562bbaa4816005f7a379fe2f5bc894289a08c0631f64263d705b81d809
```

The derived image only adds this repository's `openclaw-literature-plugin` and its production dependencies. OpenClaw's official image runs as `node` and expects state under `/home/node/.openclaw`, so the compose file mounts the host config directory there:

```text
host:      ./.openclaw-docker
container: /home/node/.openclaw
```

Large OpenClaw runtime directories are mounted as Docker named volumes instead of Windows bind mounts:

- `openclaw-plugin-runtime-deps`
- `openclaw-plugins`
- `openclaw-tasks`

This avoids slow recursive file operations and large `node_modules` trees under `.openclaw-docker/`.

### 0. Prepare the `.openclaw-docker` directory (first time only)

The `.openclaw-docker/` directory is required by `docker compose` but is **gitignored** — it does not exist on a fresh clone. You must create it and place three files inside before starting Docker.

**Step 1**: Create the directory and the env file:

```powershell
New-Item -ItemType Directory -Path ".openclaw-docker" -Force

@"
PACKY_API_KEY=your-packy-api-key
OPENCLAW_GATEWAY_TOKEN=your-gateway-token
"@ | Out-File -FilePath ".openclaw-docker/.env" -Encoding utf8
```

**Step 2**: Create the config rendering script:

```powershell
@'
import fs from "node:fs";

const templatePath = "/home/node/.openclaw/openclaw.template.json";
const outputPath = "/home/node/.openclaw/openclaw.json";
let content = fs.readFileSync(templatePath, "utf8");

for (const key of ["PACKY_API_KEY", "OPENCLAW_GATEWAY_TOKEN"]) {
  content = content.replaceAll(`$${"{"}${key}}`, process.env[key] ?? "");
}

fs.writeFileSync(outputPath, content, "utf8");
'@ | Out-File -FilePath ".openclaw-docker/render-config.mjs" -Encoding utf8 -NoNewline
```

**Step 3**: Create the agent config template. Copy `openclaw.config.example.json` as a starting point, but use `${PACKY_API_KEY}` and `${OPENCLAW_GATEWAY_TOKEN}` as placeholders for sensitive values:

```powershell
# Quick: copy the example and adjust manually
Copy-Item "openclaw.config.example.json" ".openclaw-docker/openclaw.template.json"
```

Then edit `.openclaw-docker/openclaw.template.json` and make these changes:
- Replace the hardcoded `apiKey` value under `models.providers.packyapi` with `"${PACKY_API_KEY}"`
- Replace the hardcoded gateway `token` value with `"${OPENCLAW_GATEWAY_TOKEN}"`
- Change `backendUrl` from `http://127.0.0.1:8000` to `http://literature-backend:8000`

These three files are all you need. Everything else under `.openclaw-docker/` is auto-generated by OpenClaw on first run.

Before starting Docker, set the secrets in `.openclaw-docker/.env`:

```dotenv
PACKY_API_KEY=...
OPENCLAW_GATEWAY_TOKEN=...
```

If you want real metadata enhancement or Zotero sync, also review:

- `.env.example`
- `docker-compose.yml`

Relevant optional variables include:

- `SEMANTIC_SCHOLAR_API_KEY`
- `UNPAYWALL_EMAIL`
- `CROSSREF_MAILTO`
- `NCBI_API_KEY`
- `ZOTERO_API_KEY`
- `ZOTERO_LIBRARY_ID`
- `ZOTERO_LIBRARY_TYPE`

Avoid pasting `docker compose config` output into logs or issues, because Compose expands `env_file` values and may print secrets.

### 1. Start the full stack

```powershell
docker compose up -d --build
```

This starts:

- `postgres`
- `grobid`
- `redis`
- `literature-backend`
- `celery-worker`
- `celery-beat`
- `openclaw-gateway`

### 2. Check service status

```powershell
docker compose ps -a
docker compose logs -f literature-backend
docker compose logs -f openclaw-gateway
```

### 3. Backend and worker checks

Backend health:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

Optional API smoke checks:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/plan `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"medical rag","limit":5}'
```

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"medical rag","sources":["demo"],"limit":1}'
```

### 4. OpenClaw checks

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18789/healthz
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18789/readyz
docker compose run --rm --no-deps openclaw-cli gateway status
docker compose run --rm --no-deps openclaw-cli plugins list
```

On the first OpenClaw start, the official image may install sidecar/runtime dependencies into `openclaw-plugin-runtime-deps`. This can take several minutes on a slow network. Later starts reuse the named volume and should be faster.

The dashboard is exposed at:

```text
http://127.0.0.1:18789/
```

Inside Docker, the plugin connects to the backend at:

```text
http://literature-backend:8000
```

The config template lives at `.openclaw-docker/openclaw.template.json`. `render-config.mjs` renders it to `.openclaw-docker/openclaw.json` when the gateway container starts.

The backend container is built from `Dockerfile.backend`, which uses a uv-based Python image and keeps uv's cache plus the virtual environment in Docker volumes.

## Common Startup Notes

- Use `uv`, not Conda.
- On Windows, prefer a workspace-local cache such as `.uv-cache2`.
- If you only want to test backend behavior, set `APP_ENABLE_DEMO_SOURCE='true'` and use `"sources":["demo"]`.
- `POST /v1/fulltext/ingest` and `POST /v1/ingest-pdf` coexist on purpose:
  - `/v1/ingest-pdf` matches `PROJECT.md`
  - `/v1/fulltext/ingest` is more flexible for direct content or custom PDF URLs
- The Docker stack now includes Redis and Celery services, but the most stable part today is still the backend API itself.
- OpenClaw Docker startup may spend several minutes in sidecar/runtime initialization on first boot.
- The current known issue is that OpenClaw Gateway can still become unstable in the `starting channels and sidecars...` stage even when the backend is healthy.
- If `ghcr.io/astral-sh/uv:python3.13-bookworm-slim` or the OpenClaw base image fails to pull with `unexpected EOF` or a timeout, retry after the network stabilizes.

## Quick Verification Checklist

After startup, the minimum healthy signals are:

- Backend:
  - `GET /health -> 200`
- Local or Docker OpenClaw:
  - plugin `literature` appears in `plugins list`
  - `gateway status` can probe the Gateway
- Optional:
  - `POST /v1/search`
  - `POST /v1/enrich`
  - `POST /v1/ingest-pdf`
  - `POST /v1/export`
  - `POST /v1/downloads/save`

## OpenClaw Plugin

The plugin skeleton lives in `openclaw-literature-plugin/`.

Use `openclaw.config.example.json` as the starting point for a restricted literature agent configuration. In Docker, the plugin backend URL is configured through `.openclaw-docker/openclaw.template.json`; for local OpenClaw, point it at `http://127.0.0.1:8000`.

The plugin currently exposes:

- `literature_search`
- `literature_enrich`
- `literature_summarize`
- `literature_synthesize`
- `literature_ingest_pdf`
- `literature_ingest_fulltext`
- `literature_rag_query`
- `literature_export`
- `literature_get_run`
- `literature_get_papers`
- `literature_save_download`

## Project Documents

- `PROJECT.md`: full implementation plan.
- `PROCESS.md`: implementation progress, completed work, and remaining work.
- `README-cn.md`: Chinese setup and usage guide.
