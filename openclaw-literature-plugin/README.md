# OpenClaw Literature Plugin

This plugin exposes the literature backend in this repository as a set of `literature_*` tools for OpenClaw.

It is intentionally thin:

- the plugin is only a tool adapter
- the real literature logic lives in the FastAPI backend
- which tools are actually callable depends on the active OpenClaw agent configuration

## How the Plugin Works

The plugin registers tools and forwards each call to the backend over HTTP.

Default backend URL:

```text
http://127.0.0.1:8000
```

The plugin first tries `api.pluginConfig.backendUrl`. If that is not set, it falls back to `http://127.0.0.1:8000`.

Examples:

- local OpenClaw:
  - `http://127.0.0.1:8000`
- Docker OpenClaw:
  - `http://literature-backend:8000`

## Why Some Tools Are Enabled and Some Are Not

This is the most common source of confusion.

There are two separate layers:

1. The plugin registers all available tools.
2. The active OpenClaw agent configuration decides which of those tools are allowed to be called.

So a tool can exist in the plugin, but still show up as unavailable in the OpenClaw control UI if the current agent does not include it in its `tools.allow` list.

### Current Situation in This Repository

The plugin currently registers all of these tools:

- `literature_plan`
- `literature_search`
- `literature_enrich`
- `literature_ingest_pdf`
- `literature_ingest_fulltext`
- `literature_rag_query`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`

However, the Docker OpenClaw config currently enables only this subset for the `literature` agent:

- `literature_search`
- `literature_summarize`
- `literature_synthesize`
- `literature_ingest_fulltext`
- `literature_rag_query`
- `literature_export`
- `session_status`

That means these plugin tools are registered but not currently allowed in Docker:

- `literature_plan`
- `literature_enrich`
- `literature_ingest_pdf`

This is defined in:

- active Docker template:
  - [openclaw.template.json](D:/Project/Research-agent/.openclaw-docker/openclaw.template.json)

In contrast, the example config in the repository root allows a larger set:

- `literature_plan`
- `literature_search`
- `literature_enrich`
- `literature_ingest_pdf`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`

This is defined in:

- example config:
  - [openclaw.config.example.json](D:/Project/Research-agent/openclaw.config.example.json)

### If You Want All Tools Enabled

You must add them to the active agent's `tools.allow` list in the configuration that OpenClaw is actually using.

For the Docker stack in this repository, that means editing:

- [openclaw.template.json](D:/Project/Research-agent/.openclaw-docker/openclaw.template.json)

and then recreating the gateway container so the generated `openclaw.json` is rebuilt from the template.

## Tool Reference

Below is the current full tool set exposed by the plugin.

### `literature_plan`

Purpose:

- Turn a natural-language literature request into a structured retrieval plan.

Backend endpoint:

- `POST /v1/plan`

Typical use:

- broad or ambiguous requests
- requests with topic, year range, domain, or source constraints

Parameters:

- `query: string`
- `year_from?: number`
- `year_to?: number`
- `sources?: string[]`
- `limit?: number`

Returns:

- parsed query structure
- suggested sources
- planning notes

Example:

```json
{
  "query": "large language models in healthcare",
  "year_from": 2023,
  "year_to": 2026,
  "limit": 10
}
```

### `literature_search`

Purpose:

- Search academic papers from configured scholarly sources and return ranked results.

Backend endpoint:

- `POST /v1/search`

Typical use:

- main paper retrieval
- Top N candidate papers for later enrichment, summary, export, or synthesis

Parameters:

- `query: string`
- `year_from?: number`
- `year_to?: number`
- `sources?: string[]`
- `limit?: number`

Returns:

- `run_id`
- normalized paper records
- ranking scores
- ranking reasons
- warnings per source when applicable

Example:

```json
{
  "query": "multi-agent RAG for medical question answering",
  "year_from": 2021,
  "year_to": 2026,
  "sources": ["openalex", "semantic_scholar", "arxiv"],
  "limit": 20
}
```

### `literature_enrich`

Purpose:

- Fill in missing metadata for already selected papers.

Backend endpoint:

- `POST /v1/enrich`

Typical use:

- add DOI / PMID / venue / citation / source metadata
- run after search and before export or summary

Parameters:

- `paper_ids: string[]`
- `include_search_backfill?: boolean`
- `include_oa_lookup?: boolean`

Returns:

- enriched paper records
- list of updated fields
- list of sources checked
- warnings

Notes:

- this may use Crossref, PubMed, Europe PMC, and Unpaywall
- some enrichment quality depends on external API availability and rate limits

Example:

```json
{
  "paper_ids": ["paper_123"],
  "include_search_backfill": true,
  "include_oa_lookup": true
}
```

### `literature_ingest_pdf`

Purpose:

- Resolve and ingest open-access PDFs for selected papers, then prepare them for retrieval and RAG.

Backend endpoint:

- `POST /v1/ingest-pdf`

Typical use:

- full-text preparation for grounded QA
- batch ingest by paper ID

Parameters:

- `paper_ids: string[]`
- `allow_open_access_only?: boolean`
- `prefer_grobid?: boolean`
- `chunk_size?: number`
- `chunk_overlap?: number`

Returns:

- per-paper ingest status
- chunk counts
- warnings

Notes:

- this endpoint is aligned with `PROJECT.md`
- if no legal/open PDF is available, the item may be skipped

Example:

```json
{
  "paper_ids": ["paper_123", "paper_456"],
  "allow_open_access_only": true,
  "prefer_grobid": true
}
```

### `literature_ingest_fulltext`

Purpose:

- Ingest full text directly from a raw content string or a specific PDF URL.

Backend endpoint:

- `POST /v1/fulltext/ingest`

Typical use:

- advanced or manual ingest
- direct text ingest
- ingest a known PDF URL without relying on paper-level OA resolution

Parameters:

- `paper_id: string`
- `pdf_url?: string`
- `content?: string`
- `prefer_grobid?: boolean`
- `chunk_size?: number`
- `chunk_overlap?: number`

Returns:

- source type
- chunk count
- warnings

Notes:

- more flexible than `literature_ingest_pdf`
- useful for testing and manual pipelines

Example:

```json
{
  "paper_id": "paper_123",
  "content": "Large language models in healthcare ...",
  "chunk_size": 1200,
  "chunk_overlap": 150
}
```

### `literature_rag_query`

Purpose:

- Answer a question using grounded full-text chunks already stored in the backend.

Backend endpoint:

- `POST /v1/rag/query`

Typical use:

- ask evidence-based questions about ingested papers
- compare methods or results from retrieved full text

Parameters:

- `query: string`
- `paper_ids?: string[]`
- `run_id?: string`
- `top_k?: number`

Returns:

- answer text
- retrieved context chunks
- warnings

Notes:

- this is useful only after full text has been ingested
- if nothing has been ingested yet, the backend may return a warning instead of evidence

Example:

```json
{
  "query": "What evaluation setup does this paper use?",
  "paper_ids": ["paper_123"],
  "top_k": 5
}
```

### `literature_summarize`

Purpose:

- Generate structured summaries for selected papers.

Backend endpoint:

- `POST /v1/summarize`

Typical use:

- summarize papers after search or enrichment
- produce structured fields before synthesis

Parameters:

- `paper_ids: string[]`
- `summary_level?: string`
- `prefer_llm?: boolean`

Returns:

- one-sentence summary
- research problem
- method
- dataset/materials
- findings
- limitations
- evidence

Notes:

- if LLM summarization is unavailable or disabled, the backend can fall back to heuristic summaries

Example:

```json
{
  "paper_ids": ["paper_123", "paper_456"],
  "summary_level": "detailed",
  "prefer_llm": true
}
```

### `literature_synthesize`

Purpose:

- Build a structured literature review from selected paper IDs.

Backend endpoint:

- `POST /v1/synthesize`

Typical use:

- compare papers by method
- produce a short review or synthesis after screening

Parameters:

- `paper_ids: string[]`
- `focus?: string`
- `format?: string`

Returns:

- overview
- method clusters
- research gaps
- per-paper summaries
- markdown review text

Example:

```json
{
  "paper_ids": ["paper_123", "paper_456", "paper_789"],
  "focus": "methods and datasets",
  "format": "markdown"
}
```

### `literature_export`

Purpose:

- Export search results or selected papers to a consumable format.

Backend endpoint:

- `POST /v1/export`

Typical use:

- export by `run_id`
- export by explicit `paper_ids`
- export together with synthesis output

Parameters:

- `run_id?: string`
- `paper_ids?: string[]`
- `format: "markdown" | "csv" | "bibtex" | "ris" | "json" | "zotero_json"`
- `include_synthesis?: boolean`

Returns:

- `filename`
- `media_type`
- `content`
- warnings

Example:

```json
{
  "run_id": "run_123",
  "format": "bibtex"
}
```

## Active Runtime Reminder

If you are testing in Docker and the OpenClaw UI shows some tools as unavailable, check the active file:

- [openclaw.template.json](D:/Project/Research-agent/.openclaw-docker/openclaw.template.json)

If you are testing a local non-Docker OpenClaw, check the config that your local Gateway is actually using, not only:

- [openclaw.config.example.json](D:/Project/Research-agent/openclaw.config.example.json)

The plugin can expose a tool, but the current agent may still forbid it.
