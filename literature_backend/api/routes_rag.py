from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_rag_service
from literature_backend.schemas.rag import RagQueryRequest, RagQueryResponse
from literature_backend.services.rag import RagService

router = APIRouter(prefix="/v1", tags=["rag"])
RagServiceDep = Annotated[RagService, Depends(get_rag_service)]


@router.post("/rag/query", response_model=RagQueryResponse)
async def rag_query(
    request: RagQueryRequest,
    service: RagServiceDep,
) -> RagQueryResponse:
    try:
        return service.answer(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
