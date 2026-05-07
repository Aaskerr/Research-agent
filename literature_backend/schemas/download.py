from __future__ import annotations

from pydantic import BaseModel, Field


class DownloadSaveRequest(BaseModel):
    filename: str
    content: str
    media_type: str | None = None


class DownloadSaveResponse(BaseModel):
    filename: str
    download_url: str
    media_type: str
    size_bytes: int
    warnings: list[str] = Field(default_factory=list)
