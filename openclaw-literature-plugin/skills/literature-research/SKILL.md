---
name: literature_research
description: Search, screen, summarize, synthesize, and export academic literature using dedicated literature tools.
---

# Literature Research Skill

Use this skill when the user asks to find papers, review literature, compare studies, track new publications, or generate citations.

Workflow:

1. Infer the research topic, time range, field, and desired output format when the user provides enough context.
2. Use `literature_search` instead of general web search for academic papers.
3. Prefer DOI, arXiv ID, PMID, and official publisher metadata when available.
4. Deduplicate papers by DOI, arXiv ID, PMID, and normalized title.
5. Rank results by relevance, recency, citation signal, venue/source quality, and open-access availability.
6. Do not invent citations. If metadata is missing, mark it as missing.
7. For summaries, separate claims from evidence.
8. For literature reviews, group papers by method, task, dataset, domain, and year.
9. Always include paper identifiers and source URLs when possible.
10. Use `literature_export` when the user asks for BibTeX, CSV, Markdown, RIS, or JSON output.

