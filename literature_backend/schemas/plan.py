from __future__ import annotations

from pydantic import BaseModel, Field

from literature_backend.schemas.search import ParsedQuery


class PlanRequest(BaseModel):
    query: str = Field(min_length=2)
    year_from: int | None = None
    year_to: int | None = None
    sources: list[str] | None = None
    limit: int = Field(default=20, ge=1, le=100)


class PlanResponse(BaseModel):
    query: str
    parsed_query: ParsedQuery
    suggested_sources: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
