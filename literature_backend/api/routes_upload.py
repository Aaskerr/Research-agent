from __future__ import annotations

import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile

from literature_backend.config import settings
from literature_backend.dependencies import get_fulltext_service
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.upload import UploadPdfResponse
from literature_backend.services.fulltext import FullTextService

router = APIRouter(prefix="/v1", tags=["upload"])
FullTextServiceDep = Annotated[FullTextService, Depends(get_fulltext_service)]

MAX_UPLOAD_SIZE = settings.max_upload_size_mb * 1024 * 1024


@router.post("/upload/pdf", response_model=UploadPdfResponse)
async def upload_pdf(
    file: UploadFile,
    service: FullTextServiceDep,
    title: str | None = Form(None),
) -> UploadPdfResponse:
    content_bytes = await file.read()
    if len(content_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large (max {settings.max_upload_size_mb} MB)",
        )

    sha = hashlib.sha256(content_bytes).hexdigest()[:12]
    paper_id = f"paper_{sha}_{uuid.uuid4().hex[:4]}"

    extracted_title = (
        title
        or (file.filename and file.filename.removesuffix(".pdf"))
        or "Untitled PDF"
    )

    paper = Paper(
        id=paper_id,
        title=extracted_title,
        authors=[],
        source="user_upload",
        is_open_access=True,
        url=None,
        pdf_url=None,
    )
    service.repository.save_paper(paper)

    result = service.ingest_from_bytes(
        paper_id=paper_id,
        pdf_bytes=content_bytes,
    )

    return UploadPdfResponse(
        paper_id=paper_id,
        title=extracted_title,
        source_type="user_upload",
        chunk_count=result.chunk_count,
        warnings=result.warnings,
    )
