from __future__ import annotations

from collections import defaultdict

from literature_backend.schemas.paper import Paper
from literature_backend.utils.text import normalize_title


class PaperDeduplicator:
    def deduplicate(self, papers: list[Paper]) -> list[Paper]:
        buckets: dict[str, list[Paper]] = defaultdict(list)
        for paper in papers:
            buckets[self._key_for(paper)].append(paper)

        merged: list[Paper] = []
        for group in buckets.values():
            merged.append(self._merge(group))
        return merged

    def _key_for(self, paper: Paper) -> str:
        if paper.doi:
            return f"doi:{paper.doi.casefold().strip()}"
        if paper.arxiv_id:
            return f"arxiv:{paper.arxiv_id.casefold().strip()}"
        if paper.pmid:
            return f"pmid:{paper.pmid.casefold().strip()}"
        return f"title:{normalize_title(paper.title)}"

    def _merge(self, papers: list[Paper]) -> Paper:
        best = max(papers, key=self._quality_score)
        merged_ids: dict[str, str] = {}
        sources: list[str] = []
        for paper in papers:
            merged_ids.update({key: value for key, value in paper.source_ids.items() if value})
            if paper.source not in sources:
                sources.append(paper.source)

        return best.model_copy(
            update={
                "source": ",".join(sources),
                "source_ids": merged_ids,
                "abstract": best.abstract or _first_non_empty([paper.abstract for paper in papers]),
                "pdf_url": best.pdf_url
                or _first_non_empty([_url_to_str(paper.pdf_url) for paper in papers]),
                "url": best.url or _first_non_empty([_url_to_str(paper.url) for paper in papers]),
                "citation_count": max(
                    [paper.citation_count or 0 for paper in papers],
                    default=best.citation_count or 0,
                ),
                "is_open_access": any(paper.is_open_access for paper in papers),
            }
        )

    def _quality_score(self, paper: Paper) -> tuple[int, int, int, int]:
        return (
            1 if paper.doi else 0,
            1 if paper.abstract else 0,
            1 if paper.pdf_url else 0,
            paper.citation_count or 0,
        )


def _first_non_empty(values: list[str | None]) -> str | None:
    for value in values:
        if value:
            return value
    return None


def _url_to_str(value: object | None) -> str | None:
    if value is None:
        return None
    return str(value)
