from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


class ArxivClient(LiteratureClient):
    source_name = "arxiv"
    base_url = "https://export.arxiv.org/api/query"

    def __init__(self, timeout_seconds: float = 15) -> None:
        self.timeout_seconds = timeout_seconds

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        params: dict[str, str | int] = {
            "search_query": f'all:"{query.topic}"',
            "start": 0,
            "max_results": min(limit, 100),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            text = response.text

        root = ET.fromstring(text)
        papers = [self._parse_entry(entry) for entry in root.findall("atom:entry", ATOM_NS)]
        return [
            paper
            for paper in papers
            if _within_year_range(paper.year, query.year_from, query.year_to)
        ]

    def _parse_entry(self, entry: ET.Element) -> Paper:
        title = _text(entry.find("atom:title", ATOM_NS)).replace("\n", " ").strip()
        summary = _text(entry.find("atom:summary", ATOM_NS)).replace("\n", " ").strip()
        arxiv_url = _text(entry.find("atom:id", ATOM_NS))
        arxiv_id = arxiv_url.rsplit("/", 1)[-1] if arxiv_url else None
        published = _text(entry.find("atom:published", ATOM_NS))
        year = int(published[:4]) if published[:4].isdigit() else None
        authors = [
            Author(name=_text(author.find("atom:name", ATOM_NS)))
            for author in entry.findall("atom:author", ATOM_NS)
        ]
        pdf_url = None
        for link in entry.findall("atom:link", ATOM_NS):
            if link.attrib.get("title") == "pdf":
                pdf_url = link.attrib.get("href")
                break

        return Paper(
            id=f"paper_{_stable_id('arxiv', arxiv_id or title)}",
            title=title,
            authors=authors,
            year=year,
            venue="arXiv",
            abstract=summary,
            arxiv_id=arxiv_id,
            url=arxiv_url,
            pdf_url=pdf_url,
            source=self.source_name,
            source_ids={"arxiv": arxiv_id or ""},
            is_open_access=True,
        )


def _text(element: ET.Element | None) -> str:
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]


def _within_year_range(year: int | None, year_from: int | None, year_to: int | None) -> bool:
    if year is None:
        return True
    if year_from is not None and year < year_from:
        return False
    if year_to is not None and year > year_to:
        return False
    return True

