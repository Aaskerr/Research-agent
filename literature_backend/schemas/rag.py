from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class RagQueryRequest(BaseModel):
    query: str = Field(min_length=2)
    paper_ids: list[str] | None = None
    run_id: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)

    @model_validator(mode="after")
    def validate_scope(self) -> RagQueryRequest:
        if not self.paper_ids and not self.run_id:
            raise ValueError("paper_ids or run_id is required")
        return self


class RagContextChunk(BaseModel):
    chunk_id: str
    paper_id: str
    paper_title: str
    score: float
    section: str | None = None
    excerpt: str


class RagQueryResponse(BaseModel):
    answer: str
    context_chunks: list[RagContextChunk] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
