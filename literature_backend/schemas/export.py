from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ExportFormat = Literal["bibtex", "ris", "zotero_json"]


class ExportRequest(BaseModel):
    run_id: str | None = None
    paper_ids: list[str] | None = None
    format: ExportFormat = "markdown"
    include_synthesis: bool = False
    save_download: bool = False


class ExportResponse(BaseModel):
    filename: str
    media_type: str
    content: str
    download_url: str | None = None
    warnings: list[str] = Field(default_factory=list)
