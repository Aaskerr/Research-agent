from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from literature_backend.dependencies import get_zotero_sync_service
from literature_backend.schemas.zotero import ZoteroSyncRequest, ZoteroSyncResponse
from literature_backend.services.zotero_sync import ZoteroSyncService

router = APIRouter(prefix="/v1/zotero", tags=["zotero"])
ZoteroSyncServiceDep = Annotated[ZoteroSyncService, Depends(get_zotero_sync_service)]


@router.post("/sync", response_model=ZoteroSyncResponse)
async def sync_zotero_library(
    request: ZoteroSyncRequest,
    service: ZoteroSyncServiceDep,
) -> ZoteroSyncResponse:
    return service.sync(request)
