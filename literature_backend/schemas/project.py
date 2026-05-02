from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from literature_backend.schemas.paper import Paper

ProjectRole = Literal["owner", "editor", "viewer"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


class ProjectMember(BaseModel):
    user_id: str
    display_name: str | None = None
    role: ProjectRole = "viewer"


class ProjectRecord(BaseModel):
    id: str = Field(default_factory=lambda: f"project_{uuid4().hex[:12]}")
    name: str
    description: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    members: list[ProjectMember] = Field(default_factory=list)
    paper_ids: list[str] = Field(default_factory=list)


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=2)
    description: str | None = None
    owner_user_id: str
    owner_display_name: str | None = None


class AddProjectPapersRequest(BaseModel):
    paper_ids: list[str] = Field(min_length=1)


class UpsertProjectMemberRequest(BaseModel):
    user_id: str
    display_name: str | None = None
    role: ProjectRole = "viewer"


class ProjectPapersResponse(BaseModel):
    project: ProjectRecord
    papers: list[Paper] = Field(default_factory=list)
    missing_paper_ids: list[str] = Field(default_factory=list)
