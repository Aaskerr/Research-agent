from __future__ import annotations

import hashlib
import re

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient

TAG_RE = re.compile(r"<[^>]+>")


class CrossrefClient(LiteratureClient):
    source_name = "crossref"
    base_url = "https://api.crossref.org/works"

    def __init__(self, timeout_seconds: float = 15, mailto: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.mailto = mailto

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        params: dict[str, str | int] = {
            "query.bibliographic": query.topic,
            "rows": min(limit, 100),
            "select": ",".join(
                [
                    "DOI",
                    "title",
                    "author",
                    "container-title",
                    "published-print",
                    "published-online",
                    "issued",
                    "abstract",
                    "URL",
                    "is-referenced-by-count",
                    "link",
                ]
            ),
        }
        filters: list[str] = []
        if query.year_from is not None:
            filters.append(f"from-pub-date:{query.year_from}-01-01")
        if query.year_to is not None:
            filters.append(f"until-pub-date:{query.year_to}-12-31")
        if filters:
            params["filter"] = ",".join(filters)

        headers = {"user-agent": _user_agent(self.mailto)}
        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()

        items = data.get("message", {}).get("items", [])
        return [self._parse_item(item) for item in items if item.get("title")]

    async def enrich(self, paper: Paper) -> Paper | None:
        params: dict[str, str | int] = {"rows": 1}
        if paper.doi:
            params["query"] = paper.doi
        else:
            params["query.bibliographic"] = paper.title

        headers = {"user-agent": _user_agent(self.mailto)}
        async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            items = response.json().get("message", {}).get("items", [])
        if not items:
            return None
        return self._parse_item(items[0])

    def _parse_item(self, item: dict) -> Paper:
        doi = (item.get("DOI") or "").strip().lower() or None
        title_list = item.get("title") or []
        title = title_list[0] if title_list else "Untitled"
        container = item.get("container-title") or []
        pdf_url = _pdf_url(item.get("link") or [])
        return Paper(
            id=f"paper_{_stable_id('crossref', doi or title)}",
            title=title,
            authors=[
                Author(name=" ".join(filter(None, [author.get("given"), author.get("family")])))
                for author in item.get("author", [])
                if author.get("given") or author.get("family")
            ],
            year=_extract_year(item),
            venue=container[0] if container else None,
            abstract=_clean_abstract(item.get("abstract")),
            doi=doi,
            url=item.get("URL"),
            pdf_url=pdf_url,
            citation_count=item.get("is-referenced-by-count"),
            source=self.source_name,
            source_ids={"crossref": doi or ""},
            is_open_access=bool(pdf_url),
        )


def _extract_year(item: dict) -> int | None:
    for key in ["published-print", "published-online", "issued"]:
        parts = item.get(key, {}).get("date-parts", [])
        if parts and parts[0]:
            year = parts[0][0]
            if isinstance(year, int):
                return year
    return None


def _clean_abstract(value: str | None) -> str | None:
    if not value:
        return None
    return TAG_RE.sub(" ", value).replace("\n", " ").strip() or None


def _pdf_url(links: list[dict]) -> str | None:
    for link in links:
        if str(link.get("content-type", "")).lower() == "application/pdf" and link.get("URL"):
            return link["URL"]
    return None


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]


def _user_agent(mailto: str | None) -> str:
    if mailto:
        return f"research-agent/0.1 (mailto:{mailto})"
    return "research-agent/0.1"
