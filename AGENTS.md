# AGENTS.md — Research Agent repository handbook

## Project map

| Directory | Language | Role |
|---|---|---|
| `literature_backend/` | Python | FastAPI backend (all business logic) |
| `openclaw-literature-plugin/` | TypeScript | OpenClaw plugin (thin HTTP tool adapter) |
| `tests/` | Python | Backend unit tests |
| `scripts/` | PowerShell | Diagnostics |
| `.openclaw-docker/` | JSON/JS | Docker OpenClaw config (gitignored) |

**Rule**: All real logic lives in `literature_backend/`. The plugin only forwards HTTP calls. Never add business logic to the plugin.

## Environment & build

```powershell
# Always set this before any uv command on Windows
$env:UV_CACHE_DIR = '.uv-cache2'

# Install / sync
uv sync

# Start backend (development)
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000

# Offline dev (no real APIs needed)
$env:APP_ENABLE_DEMO_SOURCE = 'true'
$env:CELERY_TASK_ALWAYS_EAGER = 'true'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

- Uses `uv` (not pip/Conda). `pyproject.toml` dependencies managed via `uv sync`.
- `.env` file is auto-loaded by `config.py` via `python-dotenv` with `override=True`. **`.env` values beat shell env vars.** Check `.env.example` for available keys.
- `packy-api` is the default model provider in Docker; local mode uses whatever `openclaw gateway` is configured with.
- DB backend: `memory` (default) or `postgres`. Demo source works with either.

## Lint & test

```powershell
# Lint (ruff)
$env:UV_CACHE_DIR = '.uv-cache2'
uv run ruff check literature_backend/

# Run all tests
uv run pytest tests/

# Run a single test file
uv run pytest tests/test_exporter.py
```

- **Ruff config**: line-length=100, select E/F/I/UP/B. `pyproject.toml` lines 31-37.
- **pytest**: no conftest.py, no fixtures required. Tests build `InMemoryRepository` + service instances directly.
- Use `fastapi.testclient.TestClient` for endpoint tests. **Never** background-start uvicorn + sleep + HTTP requests from shell scripts.

## Architecture conventions

### Config flow

```
.env (highest priority, override=True)
  → shell env vars
  → config.py defaults
```

### Backend dependency injection

`dependencies.py` uses `@lru_cache` factories to create singletons. A new service requires:
1. A factory function in `dependencies.py`
2. Registration in `main.py` router includes
3. A Pydantic schema in `schemas/`

### Plugin tool lifecycle

Tools are defined in `openclaw-literature-plugin/index.ts`. A tool is only callable by an agent if:
1. Registered in `index.ts`
2. Listed in the agent's `tools.allow` in the active OpenClaw config

There are **two** config files that matter:
- `openclaw.config.example.json` — local OpenClaw template
- `.openclaw-docker/openclaw.template.json` — Docker template (rendered to `openclaw.json` by `render-config.mjs` on container start)

**Both must be updated** when adding/removing tools. The `.openclaw-docker/` directory is gitignored; changes to it won't show in `git status` but are still tracked in the working tree.

### Agent behavior guidelines

`openclaw-literature-plugin/skills/literature-research/SKILL.md` controls agent workflows and tool selection decisions. When tool responsibility shifts between backend and Agent, update both `SKILL.md` AND the relevant config files.

### Current tool set (11 tools)

| Tool | Role |
|---|---|
| `literature_search` | Backend — external API orchestration |
| `literature_enrich` | Backend — metadata lookups |
| `literature_ingest_pdf` / `ingest_fulltext` | Backend — PDF parse + embed |
| `literature_rag_query` | Backend — vector search |
| `literature_export` | Backend — BibTeX/RIS/Zotero JSON (use `save_download:true` for download URL) |
| `literature_summarize` | Backend — heuristic only; LLM summary done by Agent |
| `literature_synthesize` | Backend — literature review clustering |
| `literature_get_run` / `get_papers` | Backend — raw data fetch for Agent formatting |
| `literature_save_download` | Backend — save any text to downloadable file |

## Key gotchas

1. **Don't test endpoints with shell scripts.** Use `TestClient` from FastAPI in a Python script. Background-starting uvicorn + sleep + curl hangs frequently on Windows.

2. **`.env` beats shell vars.** `config.py` calls `load_dotenv(override=True)`. If you set `$env:FOO='bar'` but `.env` has `FOO=baz`, you get `baz`.

3. **Write/edit tools are denied.** Agent configs block `write`, `edit`, `exec`. Agents cannot create files on the gateway filesystem. Use `literature_save_download` to persist content on the backend and get a download URL.

4. **`literature_export` returns text, not files.** Without `save_download: true`, the response is just a string. The download URL only appears when `save_download` is enabled.

5. **`literature_plan` is removed from the plugin** but the backend endpoint `POST /v1/plan` still exists. Do not re-add it to agent tool allowlists without a deliberate decision.

6. **Docker backend URL** is `http://literature-backend:8000` (Docker service name), not `127.0.0.1`.

7. **Offline smoke tests** use `"sources": ["demo"]` (not `openalex`/`semantic_scholar`/`arxiv`). The demo source returns deterministic results.

8. **Docker template rendering**: edit `openclaw.template.json`, NOT the generated `openclaw.json`. Changes to `openclaw.json` are lost on container restart.

## Repository-specific files

| File | Purpose |
|---|---|
| `PROJECT.md` | Full original implementation plan |
| `PROCESS.md` | Development progress history |
| `PROJECT_NOW.md` | Maintained current-state summary |
| `FIX/2026-5-6/*.md` | Design docs & completion reports for recent optimizations (gitignored) |
| `.env.example` | Backend env var template → copy to `.env` |
| `openclaw.config.example.json` | Local OpenClaw agent config template |
| `.openclaw-docker/openclaw.template.json` | Docker OpenClaw agent config template (gitignored) |
