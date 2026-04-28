from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_repository, get_summarizer_service
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.summary import SummarizeRequest, SummarizeResponse
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.summarizer import SummarizerService

router = APIRouter(prefix="/v1", tags=["papers"])
RepositoryDep = Annotated[LiteratureRepository, Depends(get_repository)]
SummarizerServiceDep = Annotated[SummarizerService, Depends(get_summarizer_service)]


@router.get("/papers/{paper_id}", response_model=Paper)
async def get_paper(
    paper_id: str,
    repository: RepositoryDep,
) -> Paper:
    paper = repository.get_paper(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="paper not found")
    return paper


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_papers(
    request: SummarizeRequest,
    service: SummarizerServiceDep,
) -> SummarizeResponse:
    return service.summarize(request)
