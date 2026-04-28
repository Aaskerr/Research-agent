from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_fulltext_service
from literature_backend.schemas.fulltext import (
    FullTextResponse,
    IngestFullTextRequest,
    IngestFullTextResponse,
)
from literature_backend.services.fulltext import FullTextService

router = APIRouter(prefix="/v1", tags=["fulltext"])
FullTextServiceDep = Annotated[FullTextService, Depends(get_fulltext_service)]


@router.post("/fulltext/ingest", response_model=IngestFullTextResponse)
async def ingest_fulltext(
    request: IngestFullTextRequest,
    service: FullTextServiceDep,
) -> IngestFullTextResponse:
    try:
        return service.ingest(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/fulltext/{paper_id}", response_model=FullTextResponse)
async def get_fulltext(
    paper_id: str,
    service: FullTextServiceDep,
) -> FullTextResponse:
    try:
        return service.get_document(paper_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
