from __future__ import annotations

from pydantic import BaseModel, Field


class UploadPdfResponse(BaseModel):
    paper_id: str
    title: str | None = None
    source_type: str = "user_upload"
    chunk_count: int = 0
    warnings: list[str] = Field(default_factory=list)
