from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from literature_backend.config import settings
from literature_backend.services.chunking import TextChunker
from literature_backend.services.clients.arxiv import ArxivClient
from literature_backend.services.clients.crossref import CrossrefClient
from literature_backend.services.clients.demo import DemoClient
from literature_backend.services.clients.europe_pmc import EuropePmcClient
from literature_backend.services.clients.openalex import OpenAlexClient
from literature_backend.services.clients.pubmed import PubMedClient
from literature_backend.services.clients.semantic_scholar import SemanticScholarClient
from literature_backend.services.clients.unpaywall import UnpaywallClient
from literature_backend.services.clients.zotero import ZoteroClient
from literature_backend.services.dedup import PaperDeduplicator
from literature_backend.services.downloads import DownloadService
from literature_backend.services.embeddings import EmbeddingService
from literature_backend.services.enricher import EnrichmentService
from literature_backend.services.exporter import ExportService
from literature_backend.services.fulltext import FullTextService
from literature_backend.services.llm import StructuredLLMClient
from literature_backend.services.planner import PlanningService
from literature_backend.services.presentation import PresentationService
from literature_backend.services.projects import ProjectService
from literature_backend.services.query_planner import QueryPlanner
from literature_backend.services.rag import RagService
from literature_backend.services.ranking import PaperRanker
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.repositories.memory import InMemoryRepository
from literature_backend.services.repositories.postgres import PostgresRepository
from literature_backend.services.search_service import SearchService
from literature_backend.services.summarizer import SummarizerService
from literature_backend.services.synthesizer import SynthesisService
from literature_backend.services.tracking import TrackingService
from literature_backend.services.zotero_sync import ZoteroSyncService


@lru_cache
def get_repository() -> LiteratureRepository:
    if settings.repository_backend == "postgres":
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required when REPOSITORY_BACKEND=postgres")
        return PostgresRepository(
            database_url=settings.database_url,
            schema=settings.database_schema,
            embedding_dimensions=settings.embedding_dimensions,
        )
    return InMemoryRepository()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(
        provider=settings.embedding_provider,
        dimensions=settings.embedding_dimensions,
        api_base_url=settings.embedding_api_base_url,
        api_key=settings.embedding_api_key,
        model=settings.embedding_model,
        timeout_seconds=settings.request_timeout_seconds,
    )


@lru_cache
def get_structured_llm_client() -> StructuredLLMClient:
    return StructuredLLMClient(
        base_url=settings.llm_api_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )


@lru_cache
def get_search_service() -> SearchService:
    clients = {
        "openalex": OpenAlexClient(timeout_seconds=settings.request_timeout_seconds),
        "crossref": CrossrefClient(
            timeout_seconds=settings.request_timeout_seconds,
            mailto=settings.crossref_mailto,
        ),
        "semantic_scholar": SemanticScholarClient(
            api_key=settings.semantic_scholar_api_key,
            timeout_seconds=settings.request_timeout_seconds,
        ),
        "arxiv": ArxivClient(timeout_seconds=settings.request_timeout_seconds),
        "pubmed": PubMedClient(
            timeout_seconds=settings.request_timeout_seconds,
            api_key=settings.ncbi_api_key,
        ),
        "europe_pmc": EuropePmcClient(timeout_seconds=settings.request_timeout_seconds),
    }
    if settings.enable_demo_source:
        clients["demo"] = DemoClient()

    return SearchService(
        repository=get_repository(),
        planner=QueryPlanner(),
        clients=clients,
        deduplicator=PaperDeduplicator(),
        ranker=PaperRanker(),
        default_sources=settings.default_sources,
    )


@lru_cache
def get_summarizer_service() -> SummarizerService:
    llm_client = get_structured_llm_client()
    llm_generator = None
    if llm_client.enabled:
        from literature_backend.services.summarizer import StructuredLLMSummaryGenerator

        llm_generator = StructuredLLMSummaryGenerator(llm_client)
    return SummarizerService(
        repository=get_repository(),
        llm_generator=llm_generator,
        summary_provider=settings.summary_provider,
    )


@lru_cache
def get_synthesis_service() -> SynthesisService:
    return SynthesisService(repository=get_repository(), summarizer=get_summarizer_service())


@lru_cache
def get_export_service() -> ExportService:
    return ExportService(
        repository=get_repository(),
        synthesis_service=get_synthesis_service(),
        download_service=get_downloads_service(),
    )


@lru_cache
def get_presentation_service() -> PresentationService:
    return PresentationService(
        repository=get_repository(),
        llm_client=get_structured_llm_client(),
        download_service=get_downloads_service(),
    )


@lru_cache
def get_unpaywall_client() -> UnpaywallClient:
    return UnpaywallClient(
        email=settings.unpaywall_email,
        timeout_seconds=settings.request_timeout_seconds,
    )


@lru_cache
def get_planning_service() -> PlanningService:
    return PlanningService(
        planner=QueryPlanner(),
        default_sources=settings.default_sources,
    )


@lru_cache
def get_enrichment_service() -> EnrichmentService:
    return EnrichmentService(
        repository=get_repository(),
        crossref_client=CrossrefClient(
            timeout_seconds=settings.request_timeout_seconds,
            mailto=settings.crossref_mailto,
        ),
        pubmed_client=PubMedClient(
            timeout_seconds=settings.request_timeout_seconds,
            api_key=settings.ncbi_api_key,
        ),
        europe_pmc_client=EuropePmcClient(timeout_seconds=settings.request_timeout_seconds),
        unpaywall_client=get_unpaywall_client(),
    )


@lru_cache
def get_fulltext_service() -> FullTextService:
    return FullTextService(
        repository=get_repository(),
        chunker=TextChunker(),
        embedding_service=get_embedding_service(),
        grobid_url=settings.grobid_url,
        timeout_seconds=settings.grobid_timeout_seconds,
        unpaywall_client=get_unpaywall_client(),
    )


@lru_cache
def get_rag_service() -> RagService:
    return RagService(
        repository=get_repository(),
        embedding_service=get_embedding_service(),
    )


@lru_cache
def get_project_service() -> ProjectService:
    return ProjectService(repository=get_repository())


@lru_cache
def get_tracking_service() -> TrackingService:
    return TrackingService(
        repository=get_repository(),
        search_service=get_search_service(),
    )


@lru_cache
def get_zotero_sync_service() -> ZoteroSyncService:
    return ZoteroSyncService(
        repository=get_repository(),
        zotero_client=ZoteroClient(
            timeout_seconds=settings.request_timeout_seconds,
            api_key=settings.zotero_api_key,
        ),
    )


@lru_cache
def get_downloads_service() -> DownloadService:
    return DownloadService(download_dir=Path("downloads"))
