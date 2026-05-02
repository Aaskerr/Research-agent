import asyncio

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.plan import PlanRequest
from literature_backend.schemas.project import AddProjectPapersRequest, CreateProjectRequest
from literature_backend.schemas.search import ParsedQuery, SearchResponse, SearchResultItem
from literature_backend.schemas.tracking import CreateTrackingRequest
from literature_backend.services.planner import PlanningService
from literature_backend.services.projects import ProjectService
from literature_backend.services.query_planner import QueryPlanner
from literature_backend.services.storage import InMemoryRepository
from literature_backend.services.tracking import TrackingService


class FakeSearchService:
    async def search(self, request):  # noqa: ANN001
        paper = Paper(
            id="paper_1",
            title=request.query,
            authors=[Author(name="Alice Zhang")],
            source="test",
        )
        return SearchResponse(
            run_id="run_track_1",
            query=request.query,
            parsed_query=ParsedQuery(topic=request.query),
            sources=request.sources or ["test"],
            results=[
                SearchResultItem(
                    paper=paper,
                    relevance_score=1.0,
                    reason="test",
                    rank=1,
                )
            ],
        )


def test_planning_service_suggests_biomedical_sources() -> None:
    service = PlanningService(
        planner=QueryPlanner(),
        default_sources=["openalex", "semantic_scholar", "arxiv"],
    )

    response = service.create_plan(PlanRequest(query="近五年 医学 RAG"))

    assert "pubmed" in response.suggested_sources
    assert "europe_pmc" in response.suggested_sources


def test_project_service_manages_project_library() -> None:
    repository = InMemoryRepository()
    repository.save_paper(
        Paper(
            id="paper_1",
            title="Library Paper",
            authors=[Author(name="Alice Zhang")],
            source="test",
        )
    )
    service = ProjectService(repository)
    project = service.create_project(
        CreateProjectRequest(
            name="Team Review",
            description="Shared literature project",
            owner_user_id="u1",
            owner_display_name="Alice",
        )
    )

    updated = service.add_papers(project.id, AddProjectPapersRequest(paper_ids=["paper_1"]))
    papers_response = service.get_project_papers(project.id)

    assert updated.paper_ids == ["paper_1"]
    assert papers_response.papers[0].title == "Library Paper"


def test_tracking_service_runs_and_updates_project_library() -> None:
    repository = InMemoryRepository()
    project_service = ProjectService(repository)
    project = project_service.create_project(
        CreateProjectRequest(
            name="Monitoring",
            owner_user_id="u1",
        )
    )
    service = TrackingService(repository=repository, search_service=FakeSearchService())  # type: ignore[arg-type]
    subscription = service.create_subscription(
        CreateTrackingRequest(
            query="medical agents",
            project_id=project.id,
            schedule="daily",
        )
    )

    response = asyncio.run(service.run_subscription(subscription.id))
    updated_project = repository.get_project(project.id)

    assert response.status == "completed"
    assert response.run_id == "run_track_1"
    assert updated_project is not None
    assert "paper_1" in updated_project.paper_ids
