from __future__ import annotations

import math
from datetime import UTC, datetime

from literature_backend.schemas.paper import Paper
from literature_backend.schemas.search import ParsedQuery, SearchResultItem
from literature_backend.utils.text import tokenize


class PaperRanker:
    def rank(self, papers: list[Paper], query: ParsedQuery, limit: int) -> list[SearchResultItem]:
        scored = [(paper, self.score(paper, query)) for paper in papers]
        scored.sort(key=lambda item: item[1][0], reverse=True)
        results: list[SearchResultItem] = []
        for rank, (paper, (score, reason)) in enumerate(scored[:limit], start=1):
            results.append(
                SearchResultItem(
                    paper=paper,
                    relevance_score=round(score, 4),
                    reason=reason,
                    rank=rank,
                )
            )
        return results

    def score(self, paper: Paper, query: ParsedQuery) -> tuple[float, str]:
        semantic = _token_overlap(query.keywords, paper)
        keyword = _keyword_coverage(query.must_have, paper)
        citations = _citation_score(paper.citation_count)
        recency = _recency_score(paper.year)
        venue = 1.0 if paper.venue else 0.5
        open_access = 1.0 if paper.is_open_access or paper.pdf_url else 0.0
        score = (
            0.40 * semantic
            + 0.20 * keyword
            + 0.15 * citations
            + 0.10 * recency
            + 0.10 * venue
            + 0.05 * open_access
        )
        reason = (
            f"semantic={semantic:.2f}, keyword={keyword:.2f}, citations={citations:.2f}, "
            f"recency={recency:.2f}, venue={venue:.2f}, open_access={open_access:.2f}"
        )
        return score, reason


def _paper_tokens(paper: Paper) -> set[str]:
    return set(tokenize(" ".join([paper.title, paper.abstract or "", " ".join(paper.keywords)])))


def _token_overlap(query_keywords: list[str], paper: Paper) -> float:
    if not query_keywords:
        return 0.0
    tokens = _paper_tokens(paper)
    if not tokens:
        return 0.0
    matches = sum(1 for keyword in query_keywords if keyword in tokens)
    return matches / len(query_keywords)


def _keyword_coverage(must_have: list[str], paper: Paper) -> float:
    if not must_have:
        return 0.0
    tokens = _paper_tokens(paper)
    return sum(1 for keyword in must_have if keyword in tokens) / len(must_have)


def _citation_score(citation_count: int | None) -> float:
    if not citation_count:
        return 0.0
    return min(math.log1p(citation_count) / math.log1p(1000), 1.0)


def _recency_score(year: int | None) -> float:
    if not year:
        return 0.5
    current_year = datetime.now(UTC).year
    age = max(current_year - year, 0)
    return max(0.0, 1.0 - min(age, 10) / 10)

