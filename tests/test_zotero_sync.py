from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.project import CreateProjectRequest
from literature_backend.schemas.zotero import ZoteroSyncRequest
from literature_backend.services.projects import ProjectService
from literature_backend.services.storage import InMemoryRepository
from literature_backend.services.zotero_sync import ZoteroSyncService


class FakeZoteroClient:
    def fetch_items(
        self,
        library_type: str,
        library_id: str,
        limit: int = 50,
        collection_key: str | None = None,
        api_key: str | None = None,
    ) -> list[Paper]:
        assert library_type == "users"
        assert library_id == "123"
        assert limit == 10
        assert collection_key is None
        assert api_key is None
        return [
            Paper(
                id="paper_z1",
                title="Imported from Zotero",
                authors=[Author(name="Alice Zhang")],
                source="zotero",
            )
        ]


def test_zotero_sync_imports_items_and_attaches_to_project() -> None:
    repository = InMemoryRepository()
    project = ProjectService(repository).create_project(
        CreateProjectRequest(name="Library", owner_user_id="alice")
    )
    service = ZoteroSyncService(repository=repository, zotero_client=FakeZoteroClient())  # type: ignore[arg-type]

    response = service.sync(
        ZoteroSyncRequest(
            library_type="users",
            library_id="123",
            limit=10,
            project_id=project.id,
        )
    )

    updated_project = repository.get_project(project.id)
    assert response.imported_count == 1
    assert response.paper_ids == ["paper_z1"]
    assert updated_project is not None
    assert "paper_z1" in updated_project.paper_ids
