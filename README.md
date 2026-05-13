# Research Agent

This repository implements an MVP for an OpenClaw-based literature research agent.

The first implementation focuses on a maintainable backend and a thin OpenClaw plugin:

- FastAPI backend for: search, ranking, clustering, export, PDF paper summarization, multi-round RAG querying, and LLM-generated HTML presentation pages.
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

## Required Setup Checklist

Before you run anything, decide which stack you want:

- Smallest runnable backend: local FastAPI + in-memory repository
- Local full backend: FastAPI + PostgreSQL + Redis + optional GROBID
- Local OpenClaw: your own installed OpenClaw + this plugin + the backend
- Docker full stack: backend + database + Redis + Celery + OpenClaw Gateway

### Backend `.env`

If you want a persistent local backend config, start with:

```powershell
Copy-Item .env.example .env -Force
```

All environment variables with their defaults and allowed values:

| Variable | Type | Default | Allowed / Format | Purpose |
|---|---|---|---|---|
| **Core infrastructure** ||||
| `REPOSITORY_BACKEND` | enum | `memory` | `memory` \| `postgres` | In-memory (no DB needed) vs PostgreSQL (requires `pgvector`) |
| `APP_ENABLE_DEMO_SOURCE` | bool | `false` | `true` \| `1` \| `yes` \| `on` | Enables the built-in demo search source for offline testing |
| `DEFAULT_SOURCES` | csv list | `openalex,semantic_scholar,arxiv` | any subset of available sources | Default search sources used when none specified in request |
| `CELERY_TASK_ALWAYS_EAGER` | bool | `false` | `true` \| `1` \| `yes` \| `on` | `true` = run tasks inline (no Redis needed). `false` = use Celery workers |
| **Database** ||||
| `DATABASE_URL` | string | — | `postgresql://user:pass@host:5432/db` | Required when `REPOSITORY_BACKEND=postgres` |
| `DATABASE_SCHEMA` | string | `public` | PostgreSQL schema name | Schema where tables and extensions are created |
| **Redis / Celery** ||||
| `REDIS_URL` | string | — | `redis://host:6379/0` | Required when `CELERY_TASK_ALWAYS_EAGER=false` |
| **GROBID (structured PDF parsing)** ||||
| `GROBID_URL` | string | — | `http://host:8070` | GROBID service URL. Required only for structured PDF full-text extraction |
| `GROBID_TIMEOUT_SECONDS` | float | `60` | positive number | Timeout for GROBID PDF processing requests |
| **Search API keys (all optional)** ||||
| `SEMANTIC_SCHOLAR_API_KEY` | string | — | API key string | Semantic Scholar API key for higher rate limits |
| `NCBI_API_KEY` | string | — | API key string | NCBI E-utilities key for PubMed access |
| `CROSSREF_MAILTO` | string | — | email address | Polite identifier for Crossref API |
| `UNPAYWALL_EMAIL` | string | — | email address | Required for Unpaywall OA PDF resolution |
| **Embeddings** ||||
| `EMBEDDING_PROVIDER` | string | `deterministic` | `deterministic` (built-in) or provider name | Embedding backend. `deterministic` = no external API needed |
| `EMBEDDING_DIMENSIONS` | int | `24` | ≥ 4 | Vector dimensions. Set to 24 for deterministic provider |
| `EMBEDDING_API_BASE_URL` | string | — | `https://api.example.com/v1` | Embedding API endpoint (only for non-deterministic providers) |
| `EMBEDDING_API_KEY` | string | — | API key string | Key for embedding API provider |
| `EMBEDDING_MODEL` | string | — | model ID string | Embedding model name (e.g. `text-embedding-3-small`) |
| **LLM (summarization + HTML generation)** ||||
| `SUMMARY_PROVIDER` | enum | `auto` | `auto` \| `heuristic` \| `llm` | `auto` = try LLM, fall back to heuristic. `heuristic` = rule-based only. `llm` = require LLM |
| `LLM_API_BASE_URL` | string | — | `https://api.openai.com/v1` | OpenAI-compatible API endpoint |
| `LLM_API_KEY` | string | — | API key string | Key for LLM API provider |
| `LLM_MODEL` | string | — | model ID (e.g. `gpt-4o`) | LLM model to use for summaries and HTML generation |
| `LLM_TIMEOUT_SECONDS` | float | `45` | positive number | Timeout for LLM API calls |
| `RAG_CONTEXT_LIMIT` | int | `6` | ≥ 1 | Max chunks returned per RAG query |
| **Zotero sync** ||||
| `ZOTERO_API_KEY` | string | — | Zotero API key | Required for Zotero integration |
| `ZOTERO_LIBRARY_ID` | string | — | numeric ID | Zotero user or group library ID |
| `ZOTERO_LIBRARY_TYPE` | enum | `users` | `users` \| `groups` | Library type for Zotero API |
| **Other** ||||
| `APP_NAME` | string | `Literature Research Backend` | any string | Application name shown in API docs |
| `REQUEST_TIMEOUT_SECONDS` | float | `15` | positive number | Timeout for external API calls (CrossRef, Semantic Scholar, etc.) |
| `MAX_UPLOAD_SIZE_MB` | int | `5` | >= 1 | Maximum PDF upload size in megabytes |

### Local OpenClaw requirements

If you run OpenClaw on your own machine instead of Docker:

| Item                                                              | Required             | Notes                                                                                              |
| ----------------------------------------------------------------- | -------------------- | -------------------------------------------------------------------------------------------------- |
| A working local OpenClaw install                                  | Yes                  | Install/onboard OpenClaw first                                                                     |
| Your own model/provider credentials in OpenClaw                   | Yes                  | This repository does not ship model API keys for your existing OpenClaw                            |
| Built plugin runtime `openclaw-literature-plugin/dist/index.js` | Yes                  | Run `npm install` and `npm run build` before plugin install                                    |
| `plugins.entries.literature.config.backendUrl`                  | Yes                  | Usually `http://127.0.0.1:8000`                                                                  |
| Literature multi-agent config (`agents.list`)                   | Strongly recommended | Use `scripts/sync-openclaw-literature-config.ps1` instead of copying Docker config files by hand |

### Docker OpenClaw requirements

For Docker mode, create `.openclaw-docker/.env` from the versioned example:

```powershell
Copy-Item .openclaw-docker/.env.example .openclaw-docker/.env -Force
```

Then set:

| Variable                   | Required                      | Notes                                                                           |
| -------------------------- | ----------------------------- | ------------------------------------------------------------------------------- |
| `OPENCLAW_GATEWAY_TOKEN` | Yes                           | Gateway auth token                                                              |
| `LITERATURE_BACKEND_URL` | Yes                           | Literature backend URL used by the Docker gateway                               |
| `DEEPSEEK_API_KEY`       | Yes with the current template | The current template defaults the primary model to `deepseek/deepseek-v4-pro` |
| `PACKY_API_KEY`          | No by default                 | Only needed if you switch the active model/provider to Packy                    |

> ⚠️ **Important**: `LITERATURE_BACKEND_URL` must be `http://literature-backend:8000` for Docker mode.
> Using `http://localhost:8000` will cause all tool calls to fail with "fetch failed" because
> `localhost` inside the OpenClaw container points to itself, not the backend.
> The `.env.example` already has the correct value.

`.openclaw-docker/openclaw.template.json` is Docker-oriented. It is not the right file to copy wholesale into an already-running personal OpenClaw install.

## Option 1: Start Only the Backend

### 1. Create or refresh the local Python environment

This project uses `uv`, not Conda.

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv venv
uv sync
```

If `.uv-cache2` already exists, you can reuse it.

This mode keeps the default `REPOSITORY_BACKEND=memory`, so you do not need PostgreSQL, Redis, or Celery.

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

There are two host-mode variants:

- Minimal host mode: backend + local OpenClaw only. Keep `REPOSITORY_BACKEND=memory` and set `CELERY_TASK_ALWAYS_EAGER=true`. No PostgreSQL, Redis, or Celery processes are required.
- Full host mode: backend + local OpenClaw + PostgreSQL + Redis + Celery. Add GROBID if you need PDF/full-text ingestion or RAG over parsed documents.

### 1. Prepare the local backend config

Create a local `.env` file first:

```powershell
Copy-Item .env.example .env -Force
```

Important note: this project loads `.env` with `override=True`, so values in `.env` win over shell environment variables.

If you only want the smallest working local backend, the truly required settings are the three shown below.

For the minimal host mode, these settings are enough:

```dotenv
REPOSITORY_BACKEND=memory
APP_ENABLE_DEMO_SOURCE=true
CELERY_TASK_ALWAYS_EAGER=true
```

For the full host mode, update `.env` to at least:

```dotenv
REPOSITORY_BACKEND=postgres
DATABASE_URL=postgresql://literature:literature@127.0.0.1:5432/literature
REDIS_URL=redis://127.0.0.1:6379/0
CELERY_TASK_ALWAYS_EAGER=false
GROBID_URL=http://127.0.0.1:8070
APP_ENABLE_DEMO_SOURCE=true
```

Notes:

- Use a PostgreSQL instance with the `pgvector` extension available. The easiest match is `pgvector/pgvector:pg16`.
- The backend initializes the schema and runs `CREATE EXTENSION IF NOT EXISTS vector` automatically. There is no Alembic step in this repository.
- If you do not need `/v1/ingest-pdf`, `literature_ingest_pdf`, `literature_ingest_fulltext`, or RAG over parsed PDFs, you can leave GROBID stopped.
- `SEMANTIC_SCHOLAR_API_KEY`, `NCBI_API_KEY`, `CROSSREF_MAILTO`, and `UNPAYWALL_EMAIL` are useful enhancements, not startup blockers.

### 2. Start local infrastructure for the full host mode

If you already run PostgreSQL / Redis / GROBID natively, just point `.env` at them. If not, the simplest host-mode setup is to keep the backend and OpenClaw on the host, while launching only the infrastructure services as standalone containers:

```powershell
docker volume create research-agent-postgres-data
docker run -d --name research-agent-postgres `
  -e POSTGRES_DB=literature `
  -e POSTGRES_USER=literature `
  -e POSTGRES_PASSWORD=literature `
  -p 5432:5432 `
  -v research-agent-postgres-data:/var/lib/postgresql/data `
  pgvector/pgvector:pg16

docker run -d --name research-agent-redis `
  -p 6379:6379 `
  redis:7-alpine

docker run -d --name research-agent-grobid `
  -p 8070:8070 `
  lfoppiano/grobid:0.8.1
```

Quick checks:

```powershell
docker ps --filter "name=research-agent-"
```

If `research-agent-postgres` and `research-agent-redis` are not healthy or do not stay running, fix that before starting the backend. `research-agent-grobid` is only required for the PDF/full-text features mentioned above.

### 3. Start the backend

Use the same backend command for both host modes. The difference comes from the `.env` values you set earlier:

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

The backend should come up on `http://127.0.0.1:8000/health`.

### 4. Start Celery for the full host mode

You do not need these processes in minimal host mode because `CELERY_TASK_ALWAYS_EAGER=true` runs tasks inline.

Terminal 2: worker

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run celery -A literature_backend.celery_app worker --loglevel=info
```

Terminal 3: beat

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run celery -A literature_backend.celery_app beat --loglevel=info
```

What they do:

- `celery worker` executes background tasks that would otherwise sit in Redis.
- `celery beat` triggers scheduled jobs such as tracking scans.

### 5. Install OpenClaw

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

### 6. Initialize a local Gateway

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

Your local OpenClaw must already have a working model/provider configured. This repository adds the literature plugin and agent layout, but it does not inject model API keys into an existing OpenClaw installation.

### 7. Install this repository's plugin

Build the plugin runtime entry first. This step is required for local manual install because the package declares `openclaw.runtimeExtensions = ./dist/index.js`, and OpenClaw loads that built JS file at install/runtime time.

From `openclaw-literature-plugin/`:

```powershell
cd .\openclaw-literature-plugin
npm install
npm run build
```

Then install from the repository root:

```powershell
cd ..
openclaw plugins install .\openclaw-literature-plugin
```

Quick checks:

```powershell
Test-Path .\openclaw-literature-plugin\dist\index.js
openclaw plugins inspect literature --json
openclaw plugins doctor
```

If you skip `npm run build`, local install commonly fails with:

- `runtime extension entry not found: ./dist/index.js`
- `Also not a valid hook pack: Error: package.json missing openclaw.hooks`

In this repository, the first line is the real cause: the compiled runtime entry does not exist yet. The hook-pack message is only a secondary fallback error and can be ignored once `dist/index.js` has been built.

### New Features (2026-05)

Two new capabilities were added:

| Feature | Agent | Tools |
|---------|-------|-------|
| PDF summarization | `literature-analyst` | `literature_upload_pdf` → `literature_summarize_paper` → `literature_rag_query` |
| HTML presentations | `literature-presenter` | `literature_generate_html`, `literature_cluster_papers` |

- **PDF summarization**: Upload a PDF → extract full text → LLM generates structured summary (one-sentence, problem, method, findings). Then supports multi-round RAG Q&A against the ingested paper.
- **HTML presentations**: Generate self-contained, beautifully styled HTML pages from paper data or domain analysis. Three visual styles: modern, academic, minimal. No external CSS dependencies.

### 7.1 Sync the literature agent layout into an existing OpenClaw install

Plugin install is not enough by itself for this repository's multi-agent behavior. OpenClaw can load the plugin and its bundled skills, but it does not automatically inject this repository's full `agents.list` policy into someone else's existing `openclaw.json`.

Use the repo helper after plugin install:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1
```

On Linux/macOS:

```bash
bash scripts/sync-openclaw-literature-config.sh
```

Common variants:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -BackendUrl http://127.0.0.1:8000
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -SetAsDefault
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -DryRun
```

```bash
LITERATURE_BACKEND_URL=http://127.0.0.1:8000 bash scripts/sync-openclaw-literature-config.sh
bash scripts/sync-openclaw-literature-config.sh --backend-url http://127.0.0.1:8000 --set-as-default
bash scripts/sync-openclaw-literature-config.sh --dry-run
```

What it does:

- reads the active OpenClaw config through the official `openclaw config` CLI
- merges the four literature agents by `id`
- merges `plugins.entries.literature`
- validates the result with `openclaw config validate`

`-DryRun` prints the JSON patch that would be applied, without writing anything.

If you do not pass `-BackendUrl` or `--backend-url`, both scripts will use `LITERATURE_BACKEND_URL` when it is set, and otherwise fall back to `http://127.0.0.1:8000`.

This is intentionally different from copying `.openclaw-docker/openclaw.template.json` or `.openclaw-docker/openclaw.json` wholesale. Those files are Docker-specific and may not fit an already-running personal OpenClaw setup.

Restart the Gateway:

```powershell
openclaw gateway restart
```

If you run the Gateway in the foreground:

```powershell
openclaw gateway
```

### 8. Point OpenClaw at this backend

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

### 9. Start the host-mode stack

- Minimal host mode:
  `backend`, `OpenClaw Gateway`, `dashboard`
- Full host mode:
  `backend`, `celery worker`, `celery beat`, `OpenClaw Gateway`, `dashboard`

Gateway:

```powershell
openclaw gateway
```

Dashboard:

```powershell
openclaw dashboard
```

### 10. Verify the tool connection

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

For the full host mode, also verify:

- tracking-related flows do not stall in Redis because the worker is online
- scheduled tracking scans appear in the `celery beat` logs
- PDF/full-text calls only after GROBID is up

Notes:

- The local non-Docker path is simpler to reason about when debugging backend behavior.
- The backend and OpenClaw run on the host in this option, but it is perfectly fine to keep PostgreSQL / Redis / GROBID in standalone containers.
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
OPENCLAW_GATEWAY_TOKEN=your-gateway-token
DEEPSEEK_API_KEY=your-deepseek-api-key
"@ | Out-File -FilePath ".openclaw-docker/.env" -Encoding utf8
```

Or copy the versioned example:

```powershell
Copy-Item ".openclaw-docker/.env.example" ".openclaw-docker/.env" -Force
```

**Step 2**: Create the config rendering script:

```powershell
@'
import fs from "node:fs";

const templatePath = "/home/node/.openclaw/openclaw.template.json";
const outputPath = "/home/node/.openclaw/openclaw.json";
let content = fs.readFileSync(templatePath, "utf8");

for (const key of ["PACKY_API_KEY", "DEEPSEEK_API_KEY", "OPENCLAW_GATEWAY_TOKEN", "LITERATURE_BACKEND_URL"]) {
  content = content.replaceAll(`$${"{"}${key}}`, process.env[key] ?? "");
}

fs.writeFileSync(outputPath, content, "utf8");
'@ | Out-File -FilePath ".openclaw-docker/render-config.mjs" -Encoding utf8 -NoNewline
```

**Step 3**: Create the agent config template. Copy `openclaw.config.example.json` as a starting point, but use `${DEEPSEEK_API_KEY}`, `${OPENCLAW_GATEWAY_TOKEN}`, and `${LITERATURE_BACKEND_URL}` as the important placeholders for the current default model setup:

```powershell
# Quick: copy the example and adjust manually
Copy-Item "openclaw.config.example.json" ".openclaw-docker/openclaw.template.json"
```

Then edit `.openclaw-docker/openclaw.template.json` and make these changes:

- Replace the hardcoded `apiKey` value under `models.providers.deepseek` with `"${DEEPSEEK_API_KEY}"`
- Replace the hardcoded gateway `token` value with `"${OPENCLAW_GATEWAY_TOKEN}"`
- Change `backendUrl` from `http://127.0.0.1:8000` to `"${LITERATURE_BACKEND_URL}"`

These three files are all you need. Everything else under `.openclaw-docker/` is auto-generated by OpenClaw on first run.

Before starting Docker, set the secrets in `.openclaw-docker/.env`:

```dotenv
OPENCLAW_GATEWAY_TOKEN=...
LITERATURE_BACKEND_URL=http://literature-backend:8000
DEEPSEEK_API_KEY=...
# Only needed if you later switch the active model/provider to Packy:
PACKY_API_KEY=...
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

## Official OpenClaw Notes For Sharing Agent Settings

OpenClaw's official docs split responsibilities like this:

- plugins install tools and can bundle skills
- skills can also be installed and inspected separately
- persistent agent permissions, roles, and subagent allowlists live in OpenClaw config
- config changes are meant to be applied and validated through the `openclaw config` CLI

So for this repository, the recommended way to share the literature agent setup with someone who already runs OpenClaw is:

1. install the plugin
2. merge the literature agent config into the active config with `scripts/sync-openclaw-literature-config.ps1`
3. run `openclaw config validate`

Do not tell users to copy `.openclaw-docker/openclaw.json` wholesale into an existing personal install.

Relevant official docs:

- https://docs.openclaw.ai/cli/plugins
- https://docs.openclaw.ai/cli/skills
- https://docs.openclaw.ai/tools/plugin
- https://docs.openclaw.ai/tools/skills
- https://docs.openclaw.ai/cli/config

## Common Startup Notes

- Use `uv`, not Conda.
- On Windows, prefer a workspace-local cache such as `.uv-cache2`.
- If you only want to test backend behavior, set `APP_ENABLE_DEMO_SOURCE='true'` and use `"sources":["demo"]`.
- RAG in this repository is embedding-based retrieval. It is not a chat model that freely answers from memory.
- `POST /v1/fulltext/ingest` and `POST /v1/ingest-pdf` coexist on purpose:
  - `/v1/ingest-pdf` matches `PROJECT.md`
  - `/v1/fulltext/ingest` is more flexible for direct content or custom PDF URLs
- The Docker stack now includes Redis and Celery services, but the most stable part today is still the backend API itself.
- OpenClaw Docker startup may spend several minutes in sidecar/runtime initialization on first boot.
- The current known issue is that OpenClaw Gateway can still become unstable in the `starting channels and sidecars...` stage even when the backend is healthy.
- If `ghcr.io/astral-sh/uv:python3.13-bookworm-slim` or the OpenClaw base image fails to pull with `unexpected EOF` or a timeout, retry after the network stabilizes.

## How RAG Works

The current RAG flow is:

1. search papers and save them in the repository
2. ingest full text with `POST /v1/fulltext/ingest`, `POST /v1/ingest-pdf`, or the upload route
3. split the text into chunks
4. generate an embedding for each chunk
5. embed the user query
6. run similarity search over stored chunk embeddings
7. return a grounded answer built from the top matching excerpts

Important details:

- Yes, the current RAG implementation does use embeddings.
- The retrieval logic lives in `literature_backend/services/rag.py`.
- Chunk embeddings are created during ingest in `literature_backend/services/fulltext.py`.
- PostgreSQL mode stores vectors in a `pgvector` column and searches with `embedding <=> query_vector` in `literature_backend/services/repositories/postgres.py`.
- In-memory mode also uses embeddings, but scores them with local cosine similarity in `literature_backend/services/repositories/memory.py`.
- The final answer is currently an extractive grounded response assembled from retrieved chunks, not an LLM-written synthesis.

### Default Embedding Behavior

By default, the backend uses:

```dotenv
EMBEDDING_PROVIDER=deterministic
EMBEDDING_DIMENSIONS=24
```

This means RAG already works with embeddings out of the box, but those embeddings are local deterministic vectors intended for development and smoke tests. They are not high-quality semantic embeddings from a real embedding model.

### Enable Real Embeddings

To use a real embedding API, set `.env` like this:

```dotenv
EMBEDDING_PROVIDER=openai_compatible
EMBEDDING_API_BASE_URL=https://your-embedding-endpoint
EMBEDDING_API_KEY=your_api_key
EMBEDDING_MODEL=your_embedding_model
EMBEDDING_DIMENSIONS=1536
```

Replace `1536` with the actual dimension returned by your embedding model.

Notes:

- `EMBEDDING_PROVIDER=openai_compatible` is the only non-deterministic provider currently implemented.
- The backend calls `{EMBEDDING_API_BASE_URL}/embeddings` with an OpenAI-compatible payload.
- If you use PostgreSQL, `EMBEDDING_DIMENSIONS` must match the real model output dimension because the `paper_chunks.embedding` column is created as `vector(EMBEDDING_DIMENSIONS)`.
- If you change embedding provider or dimensions after ingesting documents, re-ingest those documents so chunk embeddings are regenerated.
- If you already created the PostgreSQL schema with the wrong dimension, recreate the schema or database before re-ingesting, otherwise vector inserts may fail.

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
  - `POST /v1/rag/query`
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
