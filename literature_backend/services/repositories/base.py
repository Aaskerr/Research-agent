from __future__ import annotations

from abc import ABC, abstractmethod

from literature_backend.schemas.fulltext import FullTextDocument, TextChunk
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.project import ProjectRecord
from literature_backend.schemas.search import SearchResponse
from literature_backend.schemas.summary import PaperSummary
from literature_backend.schemas.tracking import TrackingSubscription


class LiteratureRepository(ABC):
    @abstractmethod
    def save_search_response(self, response: SearchResponse) -> None:
        """Persist a search response and its papers."""

    @abstractmethod
    def get_search_response(self, run_id: str) -> SearchResponse | None:
        """Load a saved search response."""

    @abstractmethod
    def get_paper(self, paper_id: str) -> Paper | None:
        """Load a paper by its identifier."""

    @abstractmethod
    def save_paper(self, paper: Paper) -> None:
        """Persist a single paper."""

    @abstractmethod
    def get_papers(self, paper_ids: list[str]) -> tuple[list[Paper], list[str]]:
        """Load multiple papers and return missing identifiers."""

    @abstractmethod
    def get_papers_for_run(self, run_id: str) -> list[Paper]:
        """Load all papers associated with a search run."""

    @abstractmethod
    def save_summary(self, summary: PaperSummary) -> None:
        """Persist a structured summary."""

    @abstractmethod
    def get_summary(self, paper_id: str) -> PaperSummary | None:
        """Load a previously generated summary."""

    @abstractmethod
    def save_full_text(self, document: FullTextDocument, chunks: list[TextChunk]) -> None:
        """Persist full text plus chunked representations."""

    @abstractmethod
    def get_full_text(self, paper_id: str) -> FullTextDocument | None:
        """Load a full text document."""

    @abstractmethod
    def get_chunks(self, paper_ids: list[str]) -> list[TextChunk]:
        """Load stored chunks for a set of papers."""

    @abstractmethod
    def similarity_search(
        self,
        query_embedding: list[float],
        paper_ids: list[str],
        limit: int,
    ) -> list[tuple[TextChunk, float]]:
        """Run similarity search against stored chunk embeddings."""

    @abstractmethod
    def save_project(self, project: ProjectRecord) -> None:
        """Persist a project record."""

    @abstractmethod
    def get_project(self, project_id: str) -> ProjectRecord | None:
        """Load a project by identifier."""

    @abstractmethod
    def save_tracking_subscription(self, subscription: TrackingSubscription) -> None:
        """Persist a tracking subscription."""

    @abstractmethod
    def get_tracking_subscription(self, subscription_id: str) -> TrackingSubscription | None:
        """Load a tracking subscription by identifier."""

    @abstractmethod
    def list_tracking_subscriptions(self, active_only: bool = False) -> list[TrackingSubscription]:
        """List saved tracking subscriptions."""
