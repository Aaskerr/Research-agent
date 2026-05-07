from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from literature_backend.dependencies import get_downloads_service
from literature_backend.schemas.download import (
    DownloadSaveRequest,
    DownloadSaveResponse,
)
from literature_backend.services.downloads import DownloadService

router = APIRouter(prefix="/v1", tags=["downloads"])
DownloadServiceDep = Annotated[DownloadService, Depends(get_downloads_service)]


@router.post("/downloads/save", response_model=DownloadSaveResponse)
async def save_download(
    request: DownloadSaveRequest,
    service: DownloadServiceDep,
    req: Request,
) -> DownloadSaveResponse:
    warnings: list[str] = []
    try:
        safe_name, file_path, mime, size = service.save(
            request.filename, request.content, request.media_type
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    base = f"{req.base_url.scheme}://{req.base_url.netloc}"
    download_url = f"{base}/v1/downloads/{safe_name}"
    return DownloadSaveResponse(
        filename=safe_name,
        download_url=download_url,
        media_type=mime,
        size_bytes=size,
        warnings=warnings,
    )


@router.get("/downloads/{filename:path}")
async def download_file(
    filename: str,
    service: DownloadServiceDep,
) -> FileResponse:
    safe_name = service.sanitize_filename(filename)
    file_path = service.download_dir / safe_name
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="file not found")
    mime = _infer_media_type_imported(safe_name)
    return FileResponse(
        path=str(file_path),
        media_type=mime,
        filename=safe_name,
    )


def _infer_media_type_imported(filename: str) -> str:
    from literature_backend.services.downloads import _infer_media_type

    return _infer_media_type(filename)
