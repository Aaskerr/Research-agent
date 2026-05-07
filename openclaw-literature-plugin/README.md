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

---

## Tool Set (9 tools)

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
| `literature_cluster_papers` | `POST /v1/synthesize` | Cluster papers by method/topic — returns clusters, NOT a written review |
| `literature_export` | `POST /v1/export` | BibTeX / RIS / Zotero JSON export (use `save_download:true` for a file) |
| `literature_save_download` | `POST /v1/downloads/save` | Save any text as a downloadable file; returns `download_url` for MEDIA: delivery |

### Gateway HTTP route

| Route | Auth | Purpose |
|---|---|---|
| `GET /literature/downloads/{filename}` | plugin (open) | Proxy downloads from backend — used by MEDIA: protocol |

---

## Tool Reference

### `literature_search`

Search academic papers across configured scholarly sources, with deduplication and ranking.

**Parameters:** `query`, `year_from?`, `year_to?`, `sources?` (e.g. `["openalex","arxiv"]`), `limit?`

**Returns:** `run_id`, ranked paper records, scores, reasons, warnings.

---

### `literature_enrich`

Fill in missing metadata (DOI, PMID, venue, citations, OA URLs) using Crossref, PubMed, Europe PMC, and Unpaywall.

**Parameters:** `paper_ids: string[]`, `include_search_backfill?`, `include_oa_lookup?`

**Returns:** enriched paper records, updated fields, sources checked, warnings.

---

### `literature_get_papers`

Fetch paper data by `run_id` (all papers from a previous search) or `paper_ids`.

**Parameters:** `run_id?: string`, `paper_ids?: string[]`

**Returns:** full search response (via `run_id`) or `{ papers, errors }` (via `paper_ids`).

---

### `literature_rag_query`

Grounded QA from full-text chunks already stored in the backend. Requires prior ingest.

**Parameters:** `query`, `paper_ids?`, `run_id?`, `top_k?`

**Returns:** answer text, retrieved context chunks, warnings.

---

### `literature_ingest_pdf`

Resolve and ingest open-access PDFs for selected paper IDs: download → parse (GROBID/pypdf) → chunk → embed.

**Parameters:** `paper_ids`, `allow_open_access_only?`, `prefer_grobid?`, `chunk_size?`, `chunk_overlap?`

**Returns:** per-paper ingest status, chunk counts, warnings.

---

### `literature_ingest_fulltext`

Ingest full text directly from a raw content string or a specific PDF URL. More flexible than `literature_ingest_pdf`.

**Parameters:** `paper_id`, `pdf_url?` or `content?`, `prefer_grobid?`, `chunk_size?`, `chunk_overlap?`

**Returns:** source type, chunk count, warnings.

---

### `literature_cluster_papers`

Cluster selected papers by method, topic, and year. Returns clustering results and per-paper metadata summaries.

**Important:** This returns **clusters** (scaffolding), NOT a finished review. Use the clusters to write your own literature review. Ignore the pre-generated `markdown` field.

**Parameters:** `paper_ids: string[]`, `focus?: string`, `format?: string`

**Returns:** `method_clusters`, `summaries`, `research_gaps`, `markdown` (ignore this field).

---

### `literature_export`

Export paper records from the repository as **BibTeX**, **RIS**, or **Zotero JSON**. For other formats or Agent-generated content, use `literature_save_download`.

**Parameters:** `run_id?` or `paper_ids?`, `format: "bibtex"|"ris"|"zotero_json"`, `include_synthesis?`, `save_download?`

**Returns:** `filename`, `media_type`, `content`, `download_url` (when `save_download: true`).

---

### `literature_save_download`

Save **any** text content (summaries, reviews, formatted exports) as a downloadable file. Returns a `download_url`.

**Parameters:** `filename` (e.g. `"review.md"`), `content`, `media_type?`

**Returns:** `filename`, `download_url`, `media_type`, `size_bytes`.

**Delivery:** After obtaining `download_url`, include `MEDIA: <download_url>` on its own line in your reply:

```
Here is your literature review.

MEDIA: http://127.0.0.1:18789/literature/downloads/review.md
```

OpenClaw strips the MEDIA: line from visible text and delivers the file as a native attachment on the current channel. Do NOT use `write` or `exec` — use this tool + MEDIA: instead.

---

## Configuration

### Why some tools are unavailable

Two layers control tool access:
1. The plugin registers all 9 tools
2. The active agent's `tools.allow` list determines which are actually callable

If the OpenClaw UI shows a tool as unavailable, check the active config:

- **Docker**: `.openclaw-docker/openclaw.template.json` (template — edit this, then rebuild)
- **Local**: `~/.openclaw/openclaw.json` (the config your Gateway is using)
