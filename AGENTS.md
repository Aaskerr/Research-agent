# PROJECT KNOWLEDGE BASE

**Generated:** 2026-05-11T17:43:58+08:00 | **Commit:** 833e58d | **Branch:** main

## OVERVIEW

Research agent: FastAPI literature backend + OpenClaw TypeScript plugin. Multi-agent orchestration for academic literature search, ingest, synthesis, export, summarization, and presentation generation.

## Project map

| Directory | Language | Role |
|---|---|---|
| `literature_backend/` | Python | FastAPI backend; all business logic lives here |
| `openclaw-literature-plugin/` | TypeScript | OpenClaw plugin; thin HTTP adapter + skills + plugin manifest |
| `tests/` | Python | Backend unit tests |
| `scripts/` | PowerShell | Diagnostics / validation scripts |
| `.openclaw-docker/` | JSON/JS | Docker OpenClaw state + config templates |
| `FIX/` | Markdown | Investigation / fixing / fixed reports |

**Hard rule**: All real product logic belongs in `literature_backend/`. The OpenClaw plugin must stay a thin transport layer. Do not move search / parsing / clustering / export logic into the plugin.

## WHERE TO LOOK

| Task | Location | Notes |
|------|----------|-------|
| Understand backend | `literature_backend/AGENTS.md` | Full backend reference |
| Understand service layer | `literature_backend/services/AGENTS.md` | Core business logic patterns |
| Plugin development | `openclaw-literature-plugin/AGENTS.md` | Plugin constraints + build |
| Add new API endpoint | `literature_backend/api/routes_*.py` → register in `main.py` | See `literature_backend/AGENTS.md` |
| Add new service | `literature_backend/services/` → factory in `dependencies.py` | 3-step rule: `literature_backend/AGENTS.md` |
| Agent behavior rules | `skills/*/SKILL.md` | One SKILL.md per agent |
| Debug config issues | `.openclaw-docker/openclaw.json` + `.last-good` + gateway logs | Runtime state inspection |
| Build the plugin | `openclaw-literature-plugin/` → `npm run build` | See plugin AGENTS.md |

## Environment & build

```powershell
# Always set this before any uv command on Windows
$env:UV_CACHE_DIR = '.uv-cache2'

# Install / sync Python deps
uv sync

# Start backend (development)
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000

# Offline dev (no real APIs needed)
$env:APP_ENABLE_DEMO_SOURCE = 'true'
$env:CELERY_TASK_ALWAYS_EAGER = 'true'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000

# Build / typecheck OpenClaw plugin
cd openclaw-literature-plugin
npm install
npm run check
npm run build
```

- Uses `uv` for Python; do not switch to `pip` / Conda.
- `.env` is auto-loaded by `config.py` via `python-dotenv` with `override=True`.
- `.env` values beat shell env vars.
- Docker backend URL is `http://literature-backend:8000`, not `127.0.0.1`.

## Lint & test

```powershell
$env:UV_CACHE_DIR = '.uv-cache2'
uv run ruff check literature_backend/
uv run pytest tests/
uv run pytest tests/test_exporter.py
```

- Use `fastapi.testclient.TestClient` for endpoint tests.
- Never background-start uvicorn + sleep + curl from shell scripts for tests.

## CODE MAP

| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `app: FastAPI` | App | `literature_backend/main.py` | FastAPI application entry |
| `get_repository()` | Factory | `literature_backend/dependencies.py` | DI factory for data access |
| `SearchService` | Service | `literature_backend/services/search_service.py` | Multi-source search orchestration |
| `FullTextService` | Service | `literature_backend/services/fulltext.py` | PDF text + embedding pipeline |
| `ExportService` | Service | `literature_backend/services/exporter.py` | BibTeX/RIS/Zotero export |
| `SummarizerService` | Service | `literature_backend/services/summarizer.py` | LLM paper summarization |
| `PostgresRepository` | Repo | `literature_backend/services/repositories/postgres.py` | PostgreSQL backend (339 lines) |
| `ArxivClient` | Client | `literature_backend/services/clients/arxiv.py` | ArXiv API adapter |
| `SemanticScholarClient` | Client | `literature_backend/services/clients/semantic_scholar.py` | Semantic Scholar adapter |
| `settings` | Config | `literature_backend/config.py` | Pydantic Settings singleton |
| `createLiteraturePlugin` | Plugin | `openclaw-literature-plugin/index.ts` | Plugin registration entry |
| `PresentationService` | Service | `literature_backend/services/presentation.py` | LLM HTML presentation generation |

## Current architecture

### Backend

- FastAPI app with dependency factories in `dependencies.py`
- New service work requires: factory in `dependencies.py` + router in `main.py` + schema in `schemas/`
- Full backend reference → `literature_backend/AGENTS.md`

### OpenClaw plugin

- Runtime entry source: `openclaw-literature-plugin/index.ts`
- Installed runtime entry: `openclaw-literature-plugin/dist/index.js`
- Manifest: `openclaw-literature-plugin/openclaw.plugin.json`
- Skills root: `openclaw-literature-plugin/skills/`

### Active agent layout

| Agent | Role | Main tools |
|---|---|---|
| `literature` | Orchestrator; talks to user and spawns specialists | `sessions_spawn`, `sessions_list`, `sessions_history`, `literature_get_papers`, `session_status`, `read`, `edit`, `write` |
| `literature-searcher` | Search / metadata | `literature_search`, `literature_enrich`, `literature_get_papers`, `session_status`, `read`, `edit`, `write` |
| `literature-reader` | PDF ingest / RAG / upload | `literature_ingest_pdf`, `literature_ingest_fulltext`, `literature_rag_query`, `literature_upload_pdf`, `session_status`, `read`, `edit`, `write` |
| `literature-writer` | Cluster / export / save files | `literature_cluster_papers`, `literature_export`, `literature_save_download`, `session_status`, `read`, `edit`, `write` |
| `literature-analyst` | PDF summarization + deep analysis | `literature_upload_pdf`, `literature_summarize_paper`, `literature_rag_query`, `session_status`, `read`, `edit`, `write` |
| `literature-presenter` | HTML presentation generation | `literature_generate_html`, `literature_cluster_papers`, `literature_save_download`, `session_status`, `read`, `edit`, `write` |

### Important agent behavior rules

- `literature` must never search by itself; search tasks route to `literature-searcher`.
- `literature` must never spawn to `literature` itself.
- Do not use `sessions_list` to guess legal spawn targets; use the configured routing rules in `skills/literature-research/SKILL.md`.
- All literature agents are allowed to use `read` / `edit` / `write` in their own workspace. Do not re-disable these without a deliberate design review.
- `literature-analyst` handles PDF upload + summarization + RAG Q&A in sequence; the orchestrator routes "analyze this PDF" tasks here.
- `literature-presenter` generates standalone HTML pages; the orchestrator must use `MEDIA: <download_url>` to deliver HTML files to users.

## Current tool set

### Plugin tools (12)

| Tool | Purpose |
|---|---|
| `literature_search` | External academic API orchestration |
| `literature_enrich` | Metadata enrichment |
| `literature_cluster_papers` | Structured clustering / synthesis scaffold |
| `literature_ingest_pdf` | OA PDF ingest + parse + embed |
| `literature_ingest_fulltext` | Direct full-text ingest |
| `literature_rag_query` | Grounded retrieval QA |
| `literature_upload_pdf` | User-uploaded PDF processing |
| `literature_export` | BibTeX / RIS / Zotero JSON export |
| `literature_get_papers` | Fetch by `run_id` or `paper_ids` |
| `literature_save_download` | Save arbitrary text to downloadable file |
| `literature_summarize_paper` | Structured LLM paper summary (one-sentence, problem, method, findings) |
| `literature_generate_html` | LLM-generated HTML presentation page from paper data |

### Plugin HTTP routes (2)

| Route | Purpose |
|---|---|
| `GET /literature/downloads/{filename}` | Download proxy |
| `POST /literature/upload-pdf` | Upload proxy |

## Config files that matter

There are multiple OpenClaw config files; treat them carefully.

| File | Role |
|---|---|
| `openclaw.config.example.json` | Local config template |
| `.openclaw-docker/openclaw.template.json` | Docker source-of-truth template |
| `.openclaw-docker/openclaw.json` | Rendered runtime config; volatile |
| `.openclaw-docker/openclaw.json.last-good` | Runtime restore point used by gateway |

### Rules

1. When changing agent tools / skills / routing, update both:
   - `openclaw.config.example.json`
   - `.openclaw-docker/openclaw.template.json`
2. Do not treat `.openclaw-docker/openclaw.json` as the primary editable source; it is regenerated / restored by runtime flow.
3. In Docker mode, the plugin is installed from `/opt/openclaw-literature-plugin` via CLI. `.openclaw-docker/extensions/` may be empty; that is normal.

## OpenClaw plugin development rules

### Absolute rule: check official docs before coding

Before changing **any** OpenClaw plugin code, config, manifest, skills, install flow, or runtime assumptions, you must first verify the relevant official docs.

Do this especially before editing:

- `openclaw-literature-plugin/openclaw.plugin.json`
- `openclaw-literature-plugin/package.json`
- `openclaw-literature-plugin/index.ts`
- `openclaw-literature-plugin/skills/*/SKILL.md`
- `openclaw.config.example.json`
- `.openclaw-docker/openclaw.template.json`
- `Dockerfile.openclaw`
- `docker-compose.yml`

### Official docs to check first

- Building plugins: `https://docs.openclaw.ai/plugins/building-plugins`
- Plugin manifest: `https://docs.openclaw.ai/plugins/manifest`
- Plugin install / config: `https://docs.openclaw.ai/tools/plugin`
- CLI plugin commands: `https://docs.openclaw.ai/cli/plugins`
- Skills: `https://docs.openclaw.ai/tools/skills`
- CLI skills: `https://docs.openclaw.ai/cli/skills`

### Do not guess these

Never guess the current official behavior for:

- manifest field shapes such as `skills`, `contracts`, `configSchema`
- `package.json` OpenClaw fields such as `extensions` and `runtimeExtensions`
- plugin install commands and flags
- plugin security / ownership rules
- skill discovery behavior
- CLI inspect / doctor / skills commands

If a plugin change depends on one of those, verify docs first.

### Plugin implementation constraints

1. Keep plugin logic thin; HTTP forwarders only.
2. If backend behavior changes, prefer changing the Python backend, not TS plugin logic.
3. When tool surfaces change, update all of: `index.ts`, `openclaw.plugin.json`, relevant `SKILL.md`, both config templates.
4. If plugin code changes, rebuild `dist/` and do not leave stale runtime artifacts.
5. If Docker runtime behavior changes, validate the official install / inspect flow again.
- Full plugin reference → `openclaw-literature-plugin/AGENTS.md`

## Plugin build / install / verify flow

### Build

```powershell
cd openclaw-literature-plugin
npm install
npm run check
npm run build
```

### Docker runtime install model

- Plugin source is copied into the image at `/opt/openclaw-literature-plugin`
- Docker startup installs it with:

```bash
openclaw plugins install -l /opt/openclaw-literature-plugin
```

- Runtime plugin path ownership matters; do not casually change it.

### Validation commands

Use the repo script when possible:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/check-openclaw-plugin.ps1
```

Or run the official checks manually:

```bash
openclaw plugins list --enabled --json
openclaw plugins inspect literature --json
openclaw plugins doctor
openclaw skills info literature-research
```

For this repository's Docker deployment, `http://127.0.0.1:18789/healthz` is the most reliable readiness check.

## Key gotchas

1. `literature_get_papers` is retrieval-only. It does not initiate search runs.
2. `literature_export` is for BibTeX / RIS / Zotero JSON, not arbitrary markdown or prose exports.
3. Use `literature_save_download` for arbitrary text files that should be delivered back to users.
4. `literature_plan`, `literature_summarize`, and `literature_synthesize` are not part of the active plugin surface. Do not reintroduce them casually.
5. If you change skill names, they must match folder names and use lowercase letters, digits, and hyphens only.
6. If you change tool allowlists, remember this project uses `tools.allow` heavily. Removing something from `deny` is not enough; tools must be in `allow` to be usable.
7. If runtime state behaves oddly after config changes, inspect `.openclaw-docker/openclaw.json`, `.openclaw-docker/openclaw.json.last-good`, and the running gateway logs before assuming the template is wrong.

## Repository-specific files

| File | Purpose |
|---|---|
| `PROJECT.md` | Original implementation plan |
| `PROCESS.md` | Development history |
| `PROJECT_NOW.md` | Current-state summary |
| `FIX/2026-5-8/*.md` | Recent investigation / fixing / fixed docs |
| `.env.example` | Backend env template |
| `openclaw.config.example.json` | Local OpenClaw template |
| `.openclaw-docker/openclaw.template.json` | Docker OpenClaw template |
