from __future__ import annotations

from literature_backend.schemas.rag import RagContextChunk, RagQueryRequest, RagQueryResponse
from literature_backend.services.embeddings import EmbeddingService
from literature_backend.services.repositories.base import LiteratureRepository


class RagService:
    def __init__(
        self,
        repository: LiteratureRepository,
        embedding_service: EmbeddingService,
    ) -> None:
        self.repository = repository
        self.embedding_service = embedding_service

    def answer(self, request: RagQueryRequest) -> RagQueryResponse:
        paper_ids = request.paper_ids or self._paper_ids_for_run(request.run_id)
        if not paper_ids:
            raise KeyError("No paper ids available for RAG retrieval")

        query_embedding = self.embedding_service.embed_text(request.query)
        matches = self.repository.similarity_search(query_embedding, paper_ids, request.top_k)

        warnings: list[str] = []
        if not matches:
            warnings.append("No chunk embeddings found. Ingest full text before running RAG.")
            return RagQueryResponse(
                answer="No full-text evidence is available yet for this query.",
                warnings=warnings,
            )

        context_chunks: list[RagContextChunk] = []
        answer_lines = ["Grounded answer based on the most relevant full-text chunks:"]
        for index, (chunk, score) in enumerate(matches, start=1):
            paper = self.repository.get_paper(chunk.paper_id)
            if paper is None:
                continue
            excerpt = _trim_excerpt(chunk.text)
            context_chunks.append(
                RagContextChunk(
                    chunk_id=chunk.id,
                    paper_id=chunk.paper_id,
                    paper_title=paper.title,
                    score=score,
                    section=chunk.section,
                    excerpt=excerpt,
                )
            )
            answer_lines.append(f"{index}. [{paper.title}] {excerpt}")

        return RagQueryResponse(
            answer="\n".join(answer_lines),
            context_chunks=context_chunks,
            warnings=warnings,
        )

    def _paper_ids_for_run(self, run_id: str | None) -> list[str]:
        if not run_id:
            return []
        return [paper.id for paper in self.repository.get_papers_for_run(run_id)]


def _trim_excerpt(text: str, limit: int = 280) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."
