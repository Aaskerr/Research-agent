---
name: literature_research
description: Search, screen, summarize, synthesize, and export academic literature using dedicated literature tools.
---

# Literature Research Skill

Use this skill when the user asks to find papers, review literature, compare studies, track new publications, or generate citations.

---

## Tool Selection Decision Tree

When deciding whether to call a backend tool or handle a task yourself, follow this rule:

| Task | Backend Tool | Do It Yourself |
|---|---|---|
| Search scholarly APIs | `literature_search` | — |
| Enrich metadata (DOI, PMID, etc.) | `literature_enrich` | — |
| Parse PDFs, chunk, embed | `literature_ingest_pdf` / `literature_ingest_fulltext` | — |
| Vector-based RAG query | `literature_rag_query` | — |
| Structured literature review | `literature_synthesize` | — |
| BibTeX / RIS / Zotero JSON export | `literature_export` | — |
| Markdown / CSV / JSON export | — | Use templates below from fetched data |
| Paper summarization (LLM quality) | — | Use structured summary template below |
| Paper summarization (heuristic only) | `literature_summarize` with prefer_llm=false | — |
| Query planning | — | Break down the user request yourself |

### Key Principles

1. **Never route data to a backend LLM** — you are the LLM. Use `literature_summarize` only when `prefer_llm` is false (heuristic mode). For LLM-quality summaries, fetch paper data and use the template below yourself.

2. **Never call `literature_export` for Markdown or CSV** — fetch raw data via `literature_get_run` or `literature_get_papers`, then format using the templates below. Only use `literature_export` for BibTeX, RIS, or Zotero JSON.

3. **Plan queries yourself** — do not rely on an external planner. Break down the user's request: identify concepts, time range, preferred sources, and result limit.

---

## Workflow

1. Parse the user's request yourself — identify topic, year range, sources, and desired count.
2. Use `literature_search` (not general web search) to find academic papers.
3. If data is missing and enrichment is needed, use `literature_enrich`.
4. For PDF-based evidence: use `literature_ingest_pdf` or `literature_ingest_fulltext` before `literature_rag_query`.
5. For summaries: follow the structured template below. Use fetched paper data, not the LLM summary endpoint.
6. For literature reviews: group papers by method, task, dataset, domain, and year.
7. For export with `literature_export`: only call it for BibTeX, RIS, or Zotero JSON formats.
8. For Markdown / CSV / JSON export: use `literature_get_run` or `literature_get_papers` to fetch data, then render using the templates below.
9. Always include paper identifiers (DOI, arXiv ID, PMID) and source URLs when available.
10. Do not invent citations. If metadata is missing, mark it as missing.

---

## Markdown Export Template

Produce a table directly from the paper JSON data you have:

```
# Literature Export

| Rank | Title | Year | Venue | DOI | URL |
| --- | --- | --- | --- | --- | --- |
| 1 | {{title}} | {{year}} | {{venue}} | {{doi}} | {{url}} |
```

Replace `{{...}}` with the actual field values. For titles containing `|`, escape as `\|`.

---

## CSV Export Template

Output CSV with these columns:

```
id,title,authors,year,venue,doi,arxiv_id,pmid,url,pdf_url,citation_count,source
```

Join multiple authors with `; `. Quote fields containing commas or quotes.

---

## Structured Summary Template

For each paper, produce the following fields using the paper data you have (title, abstract, keywords, etc.):

```
### {{title}}

**One-sentence summary**: ...

**Research problem**: ...

**Method**: ...

**Dataset / Materials**: ...

**Findings**: ...

**Limitations**: ...

**Evidence**: quote or cite the specific abstract / metadata lines supporting each claim.

**Source**: {{source}} | DOI: {{doi}} | URL: {{url}}
```

If the abstract is insufficient for a field, mark it as "Not available from metadata" rather than inventing.

---

## JSON Export

Return the raw paper objects as-is from `literature_get_run` or `literature_get_papers`. No transformation needed.
