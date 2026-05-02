---
name: literature_research
description: Search, screen, summarize, synthesize, and export academic literature using dedicated literature tools.
---

# Literature Research Skill

Use this skill when the user asks to find papers, review literature, compare studies, track new publications, or generate citations.

Workflow:

1. Use `literature_plan` first when the request is broad, ambiguous, or spans multiple constraints.
2. Use `literature_search` instead of general web search for academic papers.
3. Use `literature_enrich` to fill in DOI, PMID, venue, citation, and open-access PDF metadata.
4. Prefer DOI, arXiv ID, PMID, and official publisher metadata when available.
5. Deduplicate papers by DOI, arXiv ID, PMID, and normalized title.
6. Rank results by relevance, recency, citation signal, venue/source quality, and open-access availability.
7. Use `literature_ingest_pdf` or `literature_ingest_fulltext` before `literature_rag_query` when grounded full-text evidence is needed.
8. Do not invent citations. If metadata is missing, mark it as missing.
9. For summaries, separate claims from evidence.
10. For literature reviews, group papers by method, task, dataset, domain, and year.
11. Always include paper identifiers and source URLs when possible.
12. Use `literature_export` when the user asks for BibTeX, CSV, Markdown, RIS, JSON, or Zotero JSON output.
