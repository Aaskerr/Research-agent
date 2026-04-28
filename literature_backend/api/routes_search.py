from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_search_service
from literature_backend.schemas.search import SearchRequest, SearchResponse
from literature_backend.services.search_service import SearchService

router = APIRouter(prefix="/v1", tags=["search"])
SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]


@router.post("/search", response_model=SearchResponse)
async def search_papers(
    request: SearchRequest,
    service: SearchServiceDep,
) -> SearchResponse:
    if request.limit < 1:
        raise HTTPException(status_code=422, detail="limit must be greater than zero")
    return await service.search(request)


@router.get("/runs/{run_id}", response_model=SearchResponse)
async def get_search_run(
    run_id: str,
    service: SearchServiceDep,
) -> SearchResponse:
    response = service.get_run(run_id)
    if response is None:
        raise HTTPException(status_code=404, detail="search run not found")
    return response
