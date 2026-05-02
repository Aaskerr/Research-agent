from __future__ import annotations

import hashlib

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient


class EuropePmcClient(LiteratureClient):
    source_name = "europe_pmc"
    base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

    def __init__(self, timeout_seconds: float = 15) -> None:
        self.timeout_seconds = timeout_seconds

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        response = await self._request(
            _query_string(query.topic, query.year_from, query.year_to),
            limit,
        )
        return [self._parse_item(item) for item in response if item.get("title")]

    async def enrich(self, paper: Paper) -> Paper | None:
        if paper.pmid:
            query = f"EXT_ID:{paper.pmid} SRC:MED"
        elif paper.doi:
            query = f'DOI:"{paper.doi}"'
        else:
            query = f'TITLE:"{paper.title}"'
        response = await self._request(query, 1)
        if not response:
            return None
        return self._parse_item(response[0])

    async def _request(self, query: str, limit: int) -> list[dict]:
        params = {
            "query": query,
            "format": "json",
            "pageSize": min(limit, 100),
            "sort": "RELEVANCE",
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
        return data.get("resultList", {}).get("result", [])

    def _parse_item(self, item: dict) -> Paper:
        pmcid = item.get("pmcid")
        pdf_url = None
        if item.get("isOpenAccess") == "Y" and pmcid:
            pdf_url = f"https://europepmc.org/articles/{pmcid}?pdf=render"
        pmid = item.get("pmid")
        doi = (item.get("doi") or "").strip().lower() or None
        authors = [
            Author(name=name.strip())
            for name in str(item.get("authorString", "")).split(",")
            if name.strip()
        ]
        return Paper(
            id=f"paper_{_stable_id('europe_pmc', pmid or doi or item.get('id', ''))}",
            title=item.get("title") or "Untitled",
            authors=authors,
            year=_int_or_none(item.get("pubYear")),
            venue=item.get("journalTitle"),
            abstract=item.get("abstractText"),
            doi=doi,
            pmid=pmid,
            url=f"https://europepmc.org/article/{item.get('source', 'MED')}/{item.get('id')}"
            if item.get("id")
            else None,
            pdf_url=pdf_url,
            citation_count=_int_or_none(item.get("citedByCount")),
            source=self.source_name,
            source_ids={"europe_pmc": item.get("id", "")},
            is_open_access=item.get("isOpenAccess") == "Y",
        )


def _query_string(topic: str, year_from: int | None, year_to: int | None) -> str:
    query = topic
    if year_from is not None or year_to is not None:
        start = year_from or 1900
        end = year_to or 3000
        query = f'({query}) AND FIRST_PDATE:[{start} TO {end}]'
    return query


def _int_or_none(value: object) -> int | None:
    text = str(value or "")
    return int(text) if text.isdigit() else None


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
