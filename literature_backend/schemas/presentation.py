from __future__ import annotations

from pydantic import BaseModel, Field


class PresentationRequest(BaseModel):
    paper_ids: list[str] | None = None
    run_id: str | None = None
    title: str
    description: str | None = None
    style: str = "modern"
    sections: list[str] | None = None
    language: str = "zh-CN"


class PresentationResponse(BaseModel):
    filename: str
    html_content: str
    download_url: str | None = None
    warnings: list[str] = Field(default_factory=list)
