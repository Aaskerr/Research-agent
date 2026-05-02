from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from literature_backend.dependencies import get_planning_service
from literature_backend.schemas.plan import PlanRequest, PlanResponse
from literature_backend.services.planner import PlanningService

router = APIRouter(prefix="/v1", tags=["plan"])
PlanningServiceDep = Annotated[PlanningService, Depends(get_planning_service)]


@router.post("/plan", response_model=PlanResponse)
async def create_plan(
    request: PlanRequest,
    service: PlanningServiceDep,
) -> PlanResponse:
    return service.create_plan(request)
