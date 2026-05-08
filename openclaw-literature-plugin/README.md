# OpenClaw Literature Plugin

This plugin exposes the literature backend as a set of `literature_*` tools for OpenClaw.

It is intentionally thin:

- the plugin is only a tool adapter
- the real literature logic lives in the FastAPI backend
- which tools are actually callable depends on the active OpenClaw agent configuration

## How the Plugin Works

The plugin registers tools and forwards each call to the backend over HTTP.

Default backend URL: `http://127.0.0.1:8000`. Override via `plugins.entries.literature.config.backendUrl`.

Examples:
- **local**: `http://127.0.0.1:8000`
- **Docker**: `http://literature-backend:8000`

## Build And Verify

Build the installed runtime entry before Docker or local plugin install:

```bash
cd openclaw-literature-plugin
npm install
npm run build
```

The package declares:

- `openclaw.extensions`: `./index.ts` for source-aware development
- `openclaw.runtimeExtensions`: `./dist/index.js` for installed runtime loading

In Docker, the gateway now installs the plugin through the official CLI:

```bash
openclaw plugins install -l /opt/openclaw-literature-plugin
```

Recommended runtime checks:

```bash
openclaw plugins list --enabled --json
openclaw plugins inspect literature --json
openclaw plugins doctor
openclaw skills info literature-research
curl http://127.0.0.1:18789/healthz
```

For this repository's Docker deployment, `healthz` is a more reliable gateway readiness check than `openclaw gateway status --deep --require-rpc`, because the gateway runs in the foreground instead of under a systemd-managed user service.

---

## Multi-Agent Architecture

The plugin tools are split across **4 specialised agents**:

| Agent | Role | Tools |
|---|---|---|
| `literature` | Orchestrator (talks to user, spawns sub-agents, writes) | `sessions_spawn`, `sessions_list`, `sessions_history`, `literature_get_papers`, `session_status` |
| `literature-searcher` | Find papers from academic APIs | `literature_search`, `literature_enrich`, `literature_get_papers`, `session_status` |
| `literature-reader` | Parse full-text PDFs, embed, RAG query | `literature_ingest_pdf`, `literature_ingest_fulltext`, `literature_rag_query`, `literature_upload_pdf`, `session_status` |
| `literature-writer` | Cluster papers, export citations, save files | `literature_cluster_papers`, `literature_export`, `literature_save_download`, `session_status` |

Each agent has its own `SKILL.md` that only describes its own tools. The orchestrator delegates work via `sessions_spawn` and synthesises results from sub-agent announces.

### Skills

| Skill | Agent | Content |
|---|---|---|
| `literature-research` | `literature` | Orchestrator: routing table, `sessions_spawn` template, summary/markdown templates |
| `literature-searcher` | `literature-searcher` | Search specialist: serial search rules, enriched metadata guidance, announce format |
| `literature-reader` | `literature-reader` | Reader specialist: ingest workflows, upload PDF workflow, RAG strategy, announce format |
| `literature-writer` | `literature-writer` | Writer specialist: cluster/export/save workflows, announce format |

---

## Tool Set (10 tools)

Backend tools are **sensors** (get data in) and **actuators** (put data out). All writing, summarisation, and analysis is done by the Agent itself.

### Sensors — get information

| Tool | Backend | Purpose |
|---|---|---|
| `literature_search` | `POST /v1/search` | Search papers from scholarly sources |
| `literature_enrich` | `POST /v1/enrich` | Enrich metadata from Crossref/PubMed/Unpaywall |
| `literature_get_papers` | `GET /v1/runs/{run_id}` or `GET /v1/papers/{id}` | Fetch paper data by `run_id` (all papers from a search) or `paper_ids` |
| `literature_rag_query` | `POST /v1/rag/query` | Grounded QA from ingested full-text chunks |

### Actuators — output/persist

| Tool | Backend | Purpose |
|---|---|---|
| `literature_ingest_pdf` | `POST /v1/ingest-pdf` | Locate OA PDFs by paper ID, parse, chunk, embed |
| `literature_ingest_fulltext` | `POST /v1/fulltext/ingest` | Ingest raw text or a specific PDF URL |
| `literature_upload_pdf` | `POST /v1/upload/pdf` | Process a user-uploaded PDF: parse, chunk, embed, store. Returns `paper_id` |
| `literature_cluster_papers` | `POST /v1/synthesize` | Cluster papers by method/topic — returns clusters, NOT a written review |
| `literature_export` | `POST /v1/export` | BibTeX / RIS / Zotero JSON export (use `save_download:true` for a file) |
| `literature_save_download` | `POST /v1/downloads/save` | Save any text as a downloadable file; returns `download_url` for MEDIA: delivery |

### Gateway HTTP routes

| Route | Auth | Purpose |
|---|---|---|
| `GET /literature/downloads/{filename}` | plugin (open) | Proxy downloads from backend — used by MEDIA: protocol |
| `POST /literature/upload-pdf` | plugin (open) | Proxy PDF uploads to backend |
