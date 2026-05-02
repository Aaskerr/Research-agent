from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from literature_backend.dependencies import get_enrichment_service
from literature_backend.schemas.enrich import EnrichRequest, EnrichResponse
from literature_backend.services.enricher import EnrichmentService

router = APIRouter(prefix="/v1", tags=["enrich"])
EnrichmentServiceDep = Annotated[EnrichmentService, Depends(get_enrichment_service)]


@router.post("/enrich", response_model=EnrichResponse)
async def enrich_papers(
    request: EnrichRequest,
    service: EnrichmentServiceDep,
) -> EnrichResponse:
    return await service.enrich(request)
