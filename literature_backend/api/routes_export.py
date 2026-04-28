from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_export_service
from literature_backend.schemas.export import ExportRequest, ExportResponse
from literature_backend.services.exporter import ExportService

router = APIRouter(prefix="/v1", tags=["export"])
ExportServiceDep = Annotated[ExportService, Depends(get_export_service)]


@router.post("/export", response_model=ExportResponse)
async def export(
    request: ExportRequest,
    service: ExportServiceDep,
) -> ExportResponse:
    try:
        return service.export(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
