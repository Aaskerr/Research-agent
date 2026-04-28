from __future__ import annotations

from pydantic import BaseModel, Field

from literature_backend.schemas.summary import PaperSummary


class SynthesisRequest(BaseModel):
    paper_ids: list[str]
    focus: str | None = None
    format: str = "markdown"


class MethodCluster(BaseModel):
    name: str
    paper_ids: list[str]
    rationale: str


class SynthesisResponse(BaseModel):
    title: str
    overview: str
    method_clusters: list[MethodCluster] = Field(default_factory=list)
    research_gaps: list[str] = Field(default_factory=list)
    summaries: list[PaperSummary] = Field(default_factory=list)
    markdown: str
    missing_paper_ids: list[str] = Field(default_factory=list)

