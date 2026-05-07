---
name: literature_research
description: Search, screen, cluster, summarize, synthesize, and export academic literature using dedicated literature tools.
---

# Literature Research Skill

Use this skill when the user asks to find papers, review literature, compare studies, track new publications, or generate citations.

---

## Tool Selection Decision Tree

Backend tools are **sensors** (get data in) and **actuators** (put data out). Everything else you do yourself.

| Task | Backend Tool | Do It Yourself |
|---|---|---|
| Search scholarly APIs | `literature_search` | — |
| Enrich metadata (DOI, PMID, etc.) | `literature_enrich` | — |
| Parse/ingest PDFs → embed | `literature_ingest_pdf` / `literature_ingest_fulltext` | — |
| Vector-based RAG query | `literature_rag_query` | — |
| Fetch paper data | `literature_get_papers` (run_id or paper_ids) | — |
| Cluster papers by method/topic | `literature_cluster_papers` | — |
| BibTeX / RIS / Zotero JSON export | `literature_export` | — |
| Save content as downloadable file | `literature_save_download` | — |
| Paper summarisation | — | Use structured summary template below |
| Write literature review | — | Use clusters from `literature_cluster_papers` as scaffolding |
| Markdown / CSV / JSON formatting | — | Use templates below from fetched data |
| Query planning | — | Break down the user request yourself |

### Key Principles

1. **You are the writer** — the backend provides data (sensors) and file output (actuators). You provide all writing, summarising, and analysis. There is no backend summarisation or review-writing tool.

2. **`literature_cluster_papers` gives you clusters, NOT a finished review** — use the returned `method_clusters`, `summaries`, and `research_gaps` as scaffolding. Write the literature review yourself. Ignore the `markdown` field in the response.

3. **`literature_export` is for BibTeX, RIS, Zotero JSON only** — it does not accept markdown, csv, or json. Use `literature_get_papers` to fetch raw data, then format yourself.

4. **`literature_get_papers` is your single tool for fetching** — pass `run_id` to get all papers from a search, or `paper_ids` to get specific papers.

5. **Deliver files via MEDIA: protocol** — after saving content with `literature_save_download`, include `MEDIA: <download_url>` on its own line in your reply. The file will be delivered as a native attachment on any channel.

6. **Plan queries yourself** — break down the user's request: identify concepts, time range, preferred sources, and result limit.

---

## Workflow

1. Parse the user's request yourself — identify topic, year range, sources, and desired count.
2. Use `literature_search` to find papers. **Search sequentially, not in parallel:**
   a. Start with a focused query: topic keywords + `year_from` filter + single source (e.g., arxiv).
   b. If results are fewer than needed, broaden: remove year constraint, simplify keywords, add more sources.
   c. If results are 0, the query was too narrow — simplify and retry. Do NOT fire more searches after an empty result without changing strategy.
   d. Only fire **one search at a time** — wait for the results before deciding the next query.
   e. Stop searching once you have enough relevant papers for the user's request. Do NOT ask for 10 and keep searching after you have 15.
3. If data is missing and enrichment is needed, use `literature_enrich`.
4. For PDF-based evidence: use `literature_ingest_pdf` or `literature_ingest_fulltext` before `literature_rag_query`.
5. For summaries: use `literature_get_papers` to get raw data, then follow the structured summary template below.
6. For literature reviews: call `literature_cluster_papers` for clustering, then write the review yourself using the clusters as structure.
7. For export with `literature_export`: only call it for BibTeX, RIS, or Zotero JSON formats.
8. For Markdown / CSV / JSON export: use `literature_get_papers` to fetch data, then render using the templates below.
9. Always include paper identifiers (DOI, arXiv ID, PMID) and source URLs when available.
10. Do not invent citations. If metadata is missing, mark it as missing.

---

## Download Workflow

When the user wants to download content as a file:

1. **For backend-formatted exports (BibTeX, RIS, Zotero JSON)**: call `literature_export` with `save_download: true`. The response includes `download_url`.

2. **For Agent-formatted content (Markdown, CSV, JSON, reviews, summaries)**: after formatting yourself, call `literature_save_download` with `filename` and `content`. The response includes `download_url`.

3. **Deliver files via MEDIA: protocol**: after obtaining a `download_url`, include it as `MEDIA: <download_url>` on its own line in your reply. OpenClaw will strip this line from visible text and deliver the file as a native attachment on the current channel (Web UI, Telegram, WhatsApp, Discord, etc.).

   Example reply:
   ```
   Here is your literature review covering 12 papers across 3 research clusters.

   MEDIA: http://127.0.0.1:18789/literature/downloads/literature_review.md
   ```

   The user will see the text and receive the file as a downloadable attachment. Do NOT display the download URL as a Markdown link — use MEDIA: instead.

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

Return the raw paper objects as-is from `literature_get_papers`. No transformation needed.
