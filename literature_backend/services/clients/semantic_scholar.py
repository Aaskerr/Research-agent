from __future__ import annotations

import hashlib

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient


class SemanticScholarClient(LiteratureClient):
    source_name = "semantic_scholar"
    base_url = "https://api.semanticscholar.org/graph/v1/paper/search"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 15) -> None:
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        params: dict[str, str | int] = {
            "query": query.topic,
            "limit": min(limit, 100),
            "fields": ",".join(
                [
                    "title",
                    "abstract",
                    "authors",
                    "year",
                    "venue",
                    "citationCount",
                    "openAccessPdf",
                    "externalIds",
                    "url",
                ]
            ),
        }
        if query.year_from is not None or query.year_to is not None:
            start = query.year_from or ""
            end = query.year_to or ""
            params["year"] = f"{start}-{end}"

        headers = {"x-api-key": self.api_key} if self.api_key else {}
        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

        return [self._parse_paper(item) for item in data.get("data", []) if item.get("title")]

    def _parse_paper(self, item: dict) -> Paper:
        external_ids = item.get("externalIds") or {}
        doi = (external_ids.get("DOI") or "").lower() or None
        arxiv_id = external_ids.get("ArXiv")
        pmid = external_ids.get("PubMed")
        paper_id = doi or arxiv_id or item.get("paperId") or item.get("title", "")
        open_access_pdf = item.get("openAccessPdf") or {}
        return Paper(
            id=f"paper_{_stable_id('semantic_scholar', paper_id)}",
            title=item["title"],
            authors=[
                Author(name=author.get("name", "Unknown"))
                for author in item.get("authors", [])
            ],
            year=item.get("year"),
            venue=item.get("venue"),
            abstract=item.get("abstract"),
            doi=doi,
            arxiv_id=arxiv_id,
            pmid=pmid,
            url=item.get("url"),
            pdf_url=open_access_pdf.get("url"),
            citation_count=item.get("citationCount"),
            source=self.source_name,
            source_ids={"semantic_scholar": item.get("paperId", "")},
            is_open_access=bool(open_access_pdf.get("url")),
        )


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
