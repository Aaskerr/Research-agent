from __future__ import annotations

from literature_backend.schemas.plan import PlanRequest, PlanResponse
from literature_backend.schemas.search import SearchRequest
from literature_backend.services.query_planner import QueryPlanner


class PlanningService:
    def __init__(self, planner: QueryPlanner, default_sources: list[str]) -> None:
        self.planner = planner
        self.default_sources = default_sources

    def create_plan(self, request: PlanRequest) -> PlanResponse:
        parsed_query = self.planner.plan(
            SearchRequest(
                query=request.query,
                year_from=request.year_from,
                year_to=request.year_to,
                sources=request.sources,
                limit=request.limit,
            )
        )
        suggested_sources = self._suggest_sources(parsed_query)
        notes = []
        if "medicine" in parsed_query.domains:
            notes.append("Biomedical sources are recommended for this query.")
        if parsed_query.year_from is None and parsed_query.year_to is None:
            notes.append(
                "No explicit year range was detected; broader retrieval may include older papers."
            )
        return PlanResponse(
            query=request.query,
            parsed_query=parsed_query,
            suggested_sources=suggested_sources,
            notes=notes,
        )

    def _suggest_sources(self, parsed_query) -> list[str]:
        suggestions = list(self.default_sources)
        if "medicine" in parsed_query.domains:
            for source in ["pubmed", "europe_pmc"]:
                if source not in suggestions:
                    suggestions.append(source)
        if "crossref" not in suggestions:
            suggestions.append("crossref")
        return suggestions
