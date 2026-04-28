from __future__ import annotations

from pydantic import BaseModel, Field


class Evidence(BaseModel):
    claim: str
    source_section: str
    quote_or_paraphrase: str
    page: int | None = None


class PaperSummary(BaseModel):
    paper_id: str
    one_sentence_summary: str
    research_problem: str | None = None
    method: str | None = None
    dataset_or_materials: str | None = None
    main_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    relevance_to_user_query: float | None = None
    evidence: list[Evidence] = Field(default_factory=list)


class SummarizeRequest(BaseModel):
    paper_ids: list[str]
    summary_level: str = "brief"
    prefer_llm: bool = True


class SummarizeResponse(BaseModel):
    summaries: list[PaperSummary]
    missing_paper_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
