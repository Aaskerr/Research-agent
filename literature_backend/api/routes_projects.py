from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_project_service
from literature_backend.schemas.project import (
    AddProjectPapersRequest,
    CreateProjectRequest,
    ProjectPapersResponse,
    ProjectRecord,
    UpsertProjectMemberRequest,
)
from literature_backend.services.projects import ProjectService

router = APIRouter(prefix="/v1/projects", tags=["projects"])
ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]


@router.post("", response_model=ProjectRecord)
async def create_project(
    request: CreateProjectRequest,
    service: ProjectServiceDep,
) -> ProjectRecord:
    return service.create_project(request)


@router.get("/{project_id}", response_model=ProjectRecord)
async def get_project(
    project_id: str,
    service: ProjectServiceDep,
) -> ProjectRecord:
    project = service.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    return project


@router.post("/{project_id}/papers", response_model=ProjectRecord)
async def add_project_papers(
    project_id: str,
    request: AddProjectPapersRequest,
    service: ProjectServiceDep,
) -> ProjectRecord:
    try:
        return service.add_papers(project_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{project_id}/papers", response_model=ProjectPapersResponse)
async def get_project_papers(
    project_id: str,
    service: ProjectServiceDep,
) -> ProjectPapersResponse:
    try:
        return service.get_project_papers(project_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{project_id}/members", response_model=ProjectRecord)
async def upsert_project_member(
    project_id: str,
    request: UpsertProjectMemberRequest,
    service: ProjectServiceDep,
) -> ProjectRecord:
    try:
        return service.upsert_member(project_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
