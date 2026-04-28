from __future__ import annotations

import hashlib

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient


class OpenAlexClient(LiteratureClient):
    source_name = "openalex"
    base_url = "https://api.openalex.org/works"

    def __init__(self, timeout_seconds: float = 15) -> None:
        self.timeout_seconds = timeout_seconds

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        params: dict[str, str | int] = {
            "search": query.topic,
            "per-page": min(limit, 100),
            "sort": "relevance_score:desc",
        }
        filters: list[str] = []
        if query.year_from is not None:
            filters.append(f"from_publication_date:{query.year_from}-01-01")
        if query.year_to is not None:
            filters.append(f"to_publication_date:{query.year_to}-12-31")
        if filters:
            params["filter"] = ",".join(filters)

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

        return [self._parse_work(item) for item in data.get("results", []) if item.get("title")]

    def _parse_work(self, item: dict) -> Paper:
        doi = _strip_doi_url(item.get("doi"))
        paper_id = doi or item.get("id") or _stable_id(self.source_name, item.get("title", ""))
        authors = [
            Author(name=authorship.get("author", {}).get("display_name", "Unknown"))
            for authorship in item.get("authorships", [])
            if authorship.get("author")
        ]
        primary_location = item.get("primary_location") or {}
        source = primary_location.get("source") or {}
        open_access = item.get("open_access") or {}
        return Paper(
            id=f"paper_{_stable_id('openalex', paper_id)}",
            title=item["title"],
            authors=authors,
            year=item.get("publication_year"),
            venue=source.get("display_name"),
            abstract=_reconstruct_abstract(item.get("abstract_inverted_index")),
            doi=doi,
            url=item.get("doi") or item.get("id"),
            pdf_url=open_access.get("oa_url"),
            citation_count=item.get("cited_by_count"),
            source=self.source_name,
            source_ids={"openalex": item.get("id", "")},
            is_open_access=bool(open_access.get("is_oa")),
            keywords=[
                kw.get("display_name", "")
                for kw in item.get("keywords", [])
                if kw.get("display_name")
            ],
        )


def _strip_doi_url(value: str | None) -> str | None:
    if not value:
        return None
    return value.replace("https://doi.org/", "").replace("http://doi.org/", "").strip().lower()


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]


def _reconstruct_abstract(index: dict[str, list[int]] | None) -> str | None:
    if not index:
        return None
    positioned: list[tuple[int, str]] = []
    for word, positions in index.items():
        positioned.extend((position, word) for position in positions)
    return " ".join(word for _, word in sorted(positioned))
