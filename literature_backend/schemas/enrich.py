from __future__ import annotations

from pydantic import BaseModel, Field

from literature_backend.schemas.paper import Paper


class EnrichRequest(BaseModel):
    paper_ids: list[str] = Field(min_length=1)
    include_search_backfill: bool = True
    include_oa_lookup: bool = True


class EnrichResult(BaseModel):
    paper: Paper
    updated_fields: list[str] = Field(default_factory=list)
    sources_checked: list[str] = Field(default_factory=list)


class EnrichResponse(BaseModel):
    results: list[EnrichResult] = Field(default_factory=list)
    missing_paper_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
