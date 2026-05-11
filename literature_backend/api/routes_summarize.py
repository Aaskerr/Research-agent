from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from literature_backend.dependencies import get_summarizer_service
from literature_backend.schemas.summary import SummarizeRequest, SummarizeResponse
from literature_backend.services.summarizer import SummarizerService

router = APIRouter(prefix="/v1", tags=["summarize"])


@router.post("/papers/summarize", response_model=SummarizeResponse)
async def summarize_papers(
    request: SummarizeRequest,
    service: Annotated[SummarizerService, Depends(get_summarizer_service)],
) -> SummarizeResponse:
    return service.summarize(request)
