from __future__ import annotations

from pydantic import BaseModel, Field

from literature_backend.schemas.paper import Paper


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    year_from: int | None = None
    year_to: int | None = None
    sources: list[str] | None = None
    limit: int = Field(default=20, ge=1, le=100)


class ParsedQuery(BaseModel):
    topic: str
    keywords: list[str] = Field(default_factory=list)
    year_from: int | None = None
    year_to: int | None = None
    domains: list[str] = Field(default_factory=list)
    must_have: list[str] = Field(default_factory=list)
    exclude: list[str] = Field(default_factory=list)


class SearchResultItem(BaseModel):
    paper: Paper
    relevance_score: float
    reason: str
    rank: int


class SearchResponse(BaseModel):
    run_id: str
    query: str
    parsed_query: ParsedQuery
    sources: list[str]
    results: list[SearchResultItem]
    warnings: list[str] = Field(default_factory=list)

