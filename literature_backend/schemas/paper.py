from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class Author(BaseModel):
    name: str
    orcid: str | None = None


class Paper(BaseModel):
    id: str
    title: str
    authors: list[Author] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    abstract: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    pmid: str | None = None
    url: HttpUrl | None = None
    pdf_url: HttpUrl | None = None
    citation_count: int | None = None
    source: str
    source_ids: dict[str, str] = Field(default_factory=dict)
    is_open_access: bool = False
    keywords: list[str] = Field(default_factory=list)


class PaperScore(BaseModel):
    paper_id: str
    relevance_score: float
    reason: str
    rank: int

