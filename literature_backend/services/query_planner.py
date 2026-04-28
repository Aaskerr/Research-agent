from __future__ import annotations

import re
from datetime import UTC, datetime

from literature_backend.schemas.search import ParsedQuery, SearchRequest
from literature_backend.utils.text import tokenize

YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


class QueryPlanner:
    def plan(self, request: SearchRequest) -> ParsedQuery:
        years = [int(match.group(0)) for match in YEAR_RE.finditer(request.query)]
        year_from = request.year_from
        year_to = request.year_to
        if year_from is None and year_to is None and len(years) >= 2:
            year_from, year_to = min(years), max(years)
        elif year_from is None and "近五年" in request.query:
            year_to = datetime.now(UTC).year if year_to is None else year_to
            year_from = year_to - 5

        keywords = _unique(tokenize(request.query))[:12]
        domains = _infer_domains(request.query, keywords)
        must_have = keywords[:5]
        return ParsedQuery(
            topic=request.query.strip(),
            keywords=keywords,
            year_from=year_from,
            year_to=year_to,
            domains=domains,
            must_have=must_have,
            exclude=[],
        )


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _infer_domains(query: str, keywords: list[str]) -> list[str]:
    value = " ".join([query, *keywords]).casefold()
    domains: list[str] = []
    if any(term in value for term in ["medical", "clinical", "pubmed", "medicine", "医学", "临床"]):
        domains.append("medicine")
    if any(term in value for term in ["rag", "agent", "llm", "retrieval", "ai", "人工智能"]):
        domains.append("computer science")
    return domains

