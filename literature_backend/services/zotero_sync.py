from __future__ import annotations

from literature_backend.schemas.zotero import ZoteroSyncRequest, ZoteroSyncResponse
from literature_backend.services.clients.zotero import ZoteroClient
from literature_backend.services.repositories.base import LiteratureRepository


class ZoteroSyncService:
    def __init__(self, repository: LiteratureRepository, zotero_client: ZoteroClient) -> None:
        self.repository = repository
        self.zotero_client = zotero_client

    def sync(self, request: ZoteroSyncRequest) -> ZoteroSyncResponse:
        papers = self.zotero_client.fetch_items(
            library_type=request.library_type,
            library_id=request.library_id,
            collection_key=request.collection_key,
            limit=request.limit,
            api_key=request.api_key,
        )
        paper_ids: list[str] = []
        for paper in papers:
            self.repository.save_paper(paper)
            paper_ids.append(paper.id)

        if request.project_id:
            project = self.repository.get_project(request.project_id)
            if project is not None:
                project = project.model_copy(
                    update={"paper_ids": list(dict.fromkeys(project.paper_ids + paper_ids))}
                )
                self.repository.save_project(project)

        return ZoteroSyncResponse(
            imported_count=len(papers),
            paper_ids=paper_ids,
            project_id=request.project_id,
            warnings=[],
        )
