from __future__ import annotations

from datetime import UTC, datetime

from literature_backend.schemas.project import (
    AddProjectPapersRequest,
    CreateProjectRequest,
    ProjectMember,
    ProjectPapersResponse,
    ProjectRecord,
    UpsertProjectMemberRequest,
)
from literature_backend.services.repositories.base import LiteratureRepository


class ProjectService:
    def __init__(self, repository: LiteratureRepository) -> None:
        self.repository = repository

    def create_project(self, request: CreateProjectRequest) -> ProjectRecord:
        project = ProjectRecord(
            name=request.name,
            description=request.description,
            members=[
                ProjectMember(
                    user_id=request.owner_user_id,
                    display_name=request.owner_display_name,
                    role="owner",
                )
            ],
        )
        self.repository.save_project(project)
        return project

    def get_project(self, project_id: str) -> ProjectRecord | None:
        return self.repository.get_project(project_id)

    def add_papers(self, project_id: str, request: AddProjectPapersRequest) -> ProjectRecord:
        project = self._require_project(project_id)
        merged = list(dict.fromkeys(project.paper_ids + request.paper_ids))
        updated = project.model_copy(
            update={
                "paper_ids": merged,
                "updated_at": datetime.now(UTC),
            }
        )
        self.repository.save_project(updated)
        return updated

    def upsert_member(self, project_id: str, request: UpsertProjectMemberRequest) -> ProjectRecord:
        project = self._require_project(project_id)
        members = [member for member in project.members if member.user_id != request.user_id]
        members.append(
            ProjectMember(
                user_id=request.user_id,
                display_name=request.display_name,
                role=request.role,
            )
        )
        updated = project.model_copy(
            update={
                "members": members,
                "updated_at": datetime.now(UTC),
            }
        )
        self.repository.save_project(updated)
        return updated

    def get_project_papers(self, project_id: str) -> ProjectPapersResponse:
        project = self._require_project(project_id)
        papers, missing = self.repository.get_papers(project.paper_ids)
        return ProjectPapersResponse(project=project, papers=papers, missing_paper_ids=missing)

    def _require_project(self, project_id: str) -> ProjectRecord:
        project = self.repository.get_project(project_id)
        if project is None:
            raise KeyError(f"project not found: {project_id}")
        return project
