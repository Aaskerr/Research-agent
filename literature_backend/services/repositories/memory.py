from __future__ import annotations

import math
from threading import RLock

from literature_backend.schemas.fulltext import FullTextDocument, TextChunk
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.project import ProjectRecord
from literature_backend.schemas.search import SearchResponse
from literature_backend.schemas.summary import PaperSummary
from literature_backend.schemas.tracking import TrackingSubscription
from literature_backend.services.repositories.base import LiteratureRepository


class InMemoryRepository(LiteratureRepository):
    """Simple process-local repository for the MVP and tests."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._papers: dict[str, Paper] = {}
        self._runs: dict[str, SearchResponse] = {}
        self._summaries: dict[str, PaperSummary] = {}
        self._fulltexts: dict[str, FullTextDocument] = {}
        self._chunks: dict[str, list[TextChunk]] = {}
        self._projects: dict[str, ProjectRecord] = {}
        self._tracking: dict[str, TrackingSubscription] = {}

    def save_search_response(self, response: SearchResponse) -> None:
        with self._lock:
            self._runs[response.run_id] = response
            for result in response.results:
                self._papers[result.paper.id] = result.paper

    def get_search_response(self, run_id: str) -> SearchResponse | None:
        with self._lock:
            return self._runs.get(run_id)

    def get_paper(self, paper_id: str) -> Paper | None:
        with self._lock:
            return self._papers.get(paper_id)

    def save_paper(self, paper: Paper) -> None:
        with self._lock:
            self._papers[paper.id] = paper

    def get_papers(self, paper_ids: list[str]) -> tuple[list[Paper], list[str]]:
        with self._lock:
            papers: list[Paper] = []
            missing: list[str] = []
            for paper_id in paper_ids:
                paper = self._papers.get(paper_id)
                if paper is None:
                    missing.append(paper_id)
                else:
                    papers.append(paper)
            return papers, missing

    def get_papers_for_run(self, run_id: str) -> list[Paper]:
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                raise KeyError(f"search run not found: {run_id}")
            return [result.paper for result in run.results]

    def save_summary(self, summary: PaperSummary) -> None:
        with self._lock:
            self._summaries[summary.paper_id] = summary

    def get_summary(self, paper_id: str) -> PaperSummary | None:
        with self._lock:
            return self._summaries.get(paper_id)

    def save_full_text(self, document: FullTextDocument, chunks: list[TextChunk]) -> None:
        with self._lock:
            self._fulltexts[document.paper_id] = document
            self._chunks[document.paper_id] = chunks

    def get_full_text(self, paper_id: str) -> FullTextDocument | None:
        with self._lock:
            return self._fulltexts.get(paper_id)

    def get_chunks(self, paper_ids: list[str]) -> list[TextChunk]:
        with self._lock:
            chunks: list[TextChunk] = []
            for paper_id in paper_ids:
                chunks.extend(self._chunks.get(paper_id, []))
            return chunks

    def similarity_search(
        self,
        query_embedding: list[float],
        paper_ids: list[str],
        limit: int,
    ) -> list[tuple[TextChunk, float]]:
        with self._lock:
            chunks = self.get_chunks(paper_ids)
        scored = [
            (chunk, _cosine_similarity(query_embedding, chunk.embedding))
            for chunk in chunks
            if chunk.embedding
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]

    def save_project(self, project: ProjectRecord) -> None:
        with self._lock:
            self._projects[project.id] = project

    def get_project(self, project_id: str) -> ProjectRecord | None:
        with self._lock:
            return self._projects.get(project_id)

    def save_tracking_subscription(self, subscription: TrackingSubscription) -> None:
        with self._lock:
            self._tracking[subscription.id] = subscription

    def get_tracking_subscription(self, subscription_id: str) -> TrackingSubscription | None:
        with self._lock:
            return self._tracking.get(subscription_id)

    def list_tracking_subscriptions(self, active_only: bool = False) -> list[TrackingSubscription]:
        with self._lock:
            subscriptions = list(self._tracking.values())
        if active_only:
            return [subscription for subscription in subscriptions if subscription.active]
        return subscriptions


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)
