from __future__ import annotations

import asyncio
from uuid import uuid4

from literature_backend.schemas.paper import Paper
from literature_backend.schemas.search import SearchRequest, SearchResponse
from literature_backend.services.clients.base import LiteratureClient
from literature_backend.services.dedup import PaperDeduplicator
from literature_backend.services.query_planner import QueryPlanner
from literature_backend.services.ranking import PaperRanker
from literature_backend.services.repositories.base import LiteratureRepository


class SearchService:
    def __init__(
        self,
        repository: LiteratureRepository,
        planner: QueryPlanner,
        clients: dict[str, LiteratureClient],
        deduplicator: PaperDeduplicator,
        ranker: PaperRanker,
        default_sources: list[str],
    ) -> None:
        self.repository = repository
        self.planner = planner
        self.clients = clients
        self.deduplicator = deduplicator
        self.ranker = ranker
        self.default_sources = default_sources

    async def search(self, request: SearchRequest) -> SearchResponse:
        parsed_query = self.planner.plan(request)
        source_names = request.sources or self.default_sources
        warnings: list[str] = []
        active_clients: list[LiteratureClient] = []
        for source in source_names:
            client = self.clients.get(source)
            if client is None:
                warnings.append(f"Unsupported source skipped: {source}")
            else:
                active_clients.append(client)

        source_limit = min(max(request.limit * 2, 10), 100)
        tasks = [self._safe_search(client, parsed_query, source_limit) for client in active_clients]
        results_by_source = await asyncio.gather(*tasks) if tasks else []

        papers: list[Paper] = []
        for source_name, source_papers, source_warning in results_by_source:
            papers.extend(source_papers)
            if source_warning:
                warnings.append(f"{source_name}: {source_warning}")

        deduped = self.deduplicator.deduplicate(papers)
        ranked = self.ranker.rank(deduped, parsed_query, request.limit)
        response = SearchResponse(
            run_id=f"run_{uuid4().hex[:12]}",
            query=request.query,
            parsed_query=parsed_query,
            sources=[client.source_name for client in active_clients],
            results=ranked,
            warnings=warnings,
        )
        self.repository.save_search_response(response)
        return response

    def get_run(self, run_id: str) -> SearchResponse | None:
        return self.repository.get_search_response(run_id)

    async def _safe_search(
        self,
        client: LiteratureClient,
        parsed_query,
        limit: int,
    ) -> tuple[str, list[Paper], str | None]:
        try:
            return client.source_name, await client.search(parsed_query, limit), None
        except Exception as exc:  # pragma: no cover - external API/network defensive boundary.
            return client.source_name, [], str(exc)
