from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from literature_backend.dependencies import get_synthesis_service
from literature_backend.schemas.synthesis import SynthesisRequest, SynthesisResponse
from literature_backend.services.synthesizer import SynthesisService

router = APIRouter(prefix="/v1", tags=["synthesis"])
SynthesisServiceDep = Annotated[SynthesisService, Depends(get_synthesis_service)]


@router.post("/synthesize", response_model=SynthesisResponse)
async def synthesize(
    request: SynthesisRequest,
    service: SynthesisServiceDep,
) -> SynthesisResponse:
    return service.synthesize(request)
