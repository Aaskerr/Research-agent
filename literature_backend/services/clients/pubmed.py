from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET

import httpx

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient


class PubMedClient(LiteratureClient):
    source_name = "pubmed"
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    def __init__(self, timeout_seconds: float = 15, api_key: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        ids = await self._search_ids(query, limit)
        if not ids:
            return []
        return await self.fetch_by_pmids(ids)

    async def fetch_by_pmids(self, pmids: list[str]) -> list[Paper]:
        params: dict[str, str] = {
            "db": "pubmed",
            "retmode": "xml",
            "id": ",".join(pmids),
        }
        if self.api_key:
            params["api_key"] = self.api_key

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(self.efetch_url, params=params)
            response.raise_for_status()
            root = ET.fromstring(response.text)
        return [self._parse_article(article) for article in root.findall(".//PubmedArticle")]

    async def enrich(self, paper: Paper) -> Paper | None:
        pmids = [paper.pmid] if paper.pmid else []
        if not pmids and paper.title:
            parsed_query = ParsedQuery(topic=paper.title)
            pmids = await self._search_ids(parsed_query, 1)
        if not pmids:
            return None
        papers = await self.fetch_by_pmids(pmids[:1])
        return papers[0] if papers else None

    async def _search_ids(self, query: ParsedQuery, limit: int) -> list[str]:
        term = query.topic
        if query.year_from is not None or query.year_to is not None:
            start = query.year_from or 1900
            end = query.year_to or 3000
            term = f"{term} AND ({start}:{end}[pdat])"

        params: dict[str, str | int] = {
            "db": "pubmed",
            "retmode": "json",
            "retmax": min(limit, 100),
            "term": term,
            "sort": "relevance",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(self.esearch_url, params=params)
            response.raise_for_status()
            data = response.json()
        return data.get("esearchresult", {}).get("idlist", [])

    def _parse_article(self, article: ET.Element) -> Paper:
        citation = article.find("MedlineCitation")
        article_node = citation.find("Article") if citation is not None else None
        title = (
            _node_text(article_node.find("ArticleTitle"))
            if article_node is not None
            else "Untitled"
        )
        abstract_parts = []
        if article_node is not None:
            abstract = article_node.find("Abstract")
            if abstract is not None:
                abstract_parts = [
                    _node_text(element)
                    for element in abstract.findall("AbstractText")
                    if _node_text(element)
                ]
        pmid = _node_text(citation.find("PMID")) if citation is not None else None
        authors = []
        if article_node is not None:
            for author in article_node.findall("AuthorList/Author"):
                name = " ".join(
                    filter(
                        None,
                        [
                            _node_text(author.find("ForeName")),
                            _node_text(author.find("LastName")),
                        ],
                    )
                )
                if name:
                    authors.append(Author(name=name))
        doi = None
        for article_id in article.findall(".//ArticleId"):
            if article_id.attrib.get("IdType") == "doi" and article_id.text:
                doi = article_id.text.strip().lower()
                break
        journal = article_node.find("Journal") if article_node is not None else None
        year = _journal_year(journal)
        venue = _node_text(journal.find("Title")) if journal is not None else None

        return Paper(
            id=f"paper_{_stable_id('pubmed', pmid or doi or title)}",
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            abstract=" ".join(abstract_parts) or None,
            doi=doi,
            pmid=pmid,
            url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
            source=self.source_name,
            source_ids={"pubmed": pmid or ""},
        )


def _node_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return "".join(node.itertext()).strip()


def _journal_year(journal: ET.Element | None) -> int | None:
    if journal is None:
        return None
    for path in ["JournalIssue/PubDate/Year", "JournalIssue/PubDate/MedlineDate"]:
        text = _node_text(journal.find(path))
        if text[:4].isdigit():
            return int(text[:4])
    return None


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
