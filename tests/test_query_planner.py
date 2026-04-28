from literature_backend.schemas.search import SearchRequest
from literature_backend.services.query_planner import QueryPlanner


def test_query_planner_extracts_keywords_and_years() -> None:
    planner = QueryPlanner()
    plan = planner.plan(
        SearchRequest(
            query="Find 2021-2026 multi-agent RAG papers for medical question answering",
        )
    )

    assert plan.year_from == 2021
    assert plan.year_to == 2026
    assert "rag" in plan.keywords
    assert "medicine" in plan.domains

