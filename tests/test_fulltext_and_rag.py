from literature_backend.schemas.fulltext import IngestFullTextRequest
from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.rag import RagQueryRequest
from literature_backend.schemas.search import ParsedQuery, SearchResponse, SearchResultItem
from literature_backend.services.chunking import TextChunker
from literature_backend.services.embeddings import EmbeddingService
from literature_backend.services.fulltext import FullTextService
from literature_backend.services.rag import RagService
from literature_backend.services.storage import InMemoryRepository


def test_fulltext_ingest_chunks_content_and_supports_rag() -> None:
    repository = InMemoryRepository()
    paper = Paper(
        id="paper_1",
        title="Medical Multi-Agent RAG",
        authors=[Author(name="Alice Zhang")],
        abstract="A system for evidence-grounded clinical question answering.",
        source="test",
    )
    repository.save_search_response(
        SearchResponse(
            run_id="run_1",
            query="medical rag",
            parsed_query=ParsedQuery(topic="medical rag"),
            sources=["test"],
            results=[
                SearchResultItem(
                    paper=paper,
                    relevance_score=1.0,
                    reason="seed",
                    rank=1,
                )
            ],
        )
    )

    fulltext = FullTextService(
        repository=repository,
        chunker=TextChunker(),
        embedding_service=EmbeddingService(dimensions=16),
    )
    ingest_response = fulltext.ingest(
        IngestFullTextRequest(
            paper_id="paper_1",
            content=(
                "This paper proposes a multi-agent retrieval augmented generation pipeline for "
                "medical question answering. The system routes sub-questions to specialized "
                "agents and retrieves evidence from guideline documents before generating answers. "
                "It also compares answer quality against physician-authored references and reports "
                "better groundedness across multiple benchmark questions."
            ),
            chunk_size=200,
            chunk_overlap=20,
        )
    )

    assert ingest_response.chunk_count >= 2
    document = fulltext.get_document("paper_1")
    assert document.document.source_type == "manual"
    assert document.chunks

    rag = RagService(repository=repository, embedding_service=EmbeddingService(dimensions=16))
    answer = rag.answer(
        RagQueryRequest(
            query="How does it answer medical questions?",
            paper_ids=["paper_1"],
        )
    )

    assert "medical question answering" in answer.answer.lower()
    assert answer.context_chunks
