from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

LibraryType = Literal["users", "groups"]


class ZoteroSyncRequest(BaseModel):
    library_type: LibraryType = "users"
    library_id: str
    collection_key: str | None = None
    api_key: str | None = None
    limit: int = Field(default=50, ge=1, le=100)
    project_id: str | None = None


class ZoteroSyncResponse(BaseModel):
    imported_count: int
    paper_ids: list[str] = Field(default_factory=list)
    project_id: str | None = None
    warnings: list[str] = Field(default_factory=list)
