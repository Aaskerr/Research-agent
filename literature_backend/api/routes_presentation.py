from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from literature_backend.dependencies import get_presentation_service
from literature_backend.schemas.presentation import PresentationRequest, PresentationResponse
from literature_backend.services.presentation import PresentationService

router = APIRouter(prefix="/v1", tags=["presentation"])
PresentationServiceDep = Annotated[PresentationService, Depends(get_presentation_service)]


@router.post("/presentations/generate", response_model=PresentationResponse)
async def generate_presentation(
    request: PresentationRequest,
    service: PresentationServiceDep,
    req: Request,
) -> PresentationResponse:
    if not request.paper_ids and not request.run_id:
        raise HTTPException(status_code=400, detail="paper_ids or run_id required")
    base_url = f"{req.base_url.scheme}://{req.base_url.netloc}"
    return service.generate(request, base_url=base_url)
