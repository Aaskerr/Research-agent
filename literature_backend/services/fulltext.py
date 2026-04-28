from __future__ import annotations

import httpx

from literature_backend.schemas.fulltext import (
    FullTextDocument,
    FullTextResponse,
    IngestFullTextRequest,
    IngestFullTextResponse,
)
from literature_backend.services.chunking import TextChunker
from literature_backend.services.embeddings import EmbeddingService
from literature_backend.services.pdf_parser import GrobidClient, PypdfExtractor
from literature_backend.services.repositories.base import LiteratureRepository


class FullTextService:
    def __init__(
        self,
        repository: LiteratureRepository,
        chunker: TextChunker,
        embedding_service: EmbeddingService,
        grobid_url: str | None = None,
        timeout_seconds: float = 60,
    ) -> None:
        self.repository = repository
        self.chunker = chunker
        self.embedding_service = embedding_service
        self.timeout_seconds = timeout_seconds
        self._pdf_extractor = PypdfExtractor()
        self._grobid_extractor = GrobidClient(grobid_url, timeout_seconds) if grobid_url else None

    def ingest(self, request: IngestFullTextRequest) -> IngestFullTextResponse:
        paper = self.repository.get_paper(request.paper_id)
        if paper is None:
            raise KeyError(f"paper not found: {request.paper_id}")

        warnings: list[str] = []
        if request.content:
            content = request.content
            source_type = "manual"
        else:
            pdf_url = str(request.pdf_url or paper.pdf_url or "")
            if not pdf_url:
                raise KeyError("No full text content or PDF URL available for this paper")
            pdf_bytes = self._download_pdf(pdf_url)
            content, source_type, warning = self._extract_from_pdf(
                pdf_bytes=pdf_bytes,
                prefer_grobid=request.prefer_grobid,
            )
            if warning:
                warnings.append(warning)

        chunks = self.chunker.split(
            paper_id=request.paper_id,
            content=content,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap,
        )
        embeddings = (
            self.embedding_service.embed_texts([chunk.text for chunk in chunks])
            if chunks
            else []
        )
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk.embedding = embedding

        document = FullTextDocument(
            paper_id=request.paper_id,
            source_type=source_type,
            content=content,
            pdf_url=request.pdf_url or paper.pdf_url,
            section_count=1,
            chunk_count=len(chunks),
        )
        self.repository.save_full_text(document, chunks)
        return IngestFullTextResponse(
            paper_id=request.paper_id,
            source_type=source_type,
            chunk_count=len(chunks),
            warnings=warnings,
        )

    def get_document(self, paper_id: str) -> FullTextResponse:
        document = self.repository.get_full_text(paper_id)
        if document is None:
            raise KeyError(f"full text not found for paper: {paper_id}")
        return FullTextResponse(document=document, chunks=self.repository.get_chunks([paper_id]))

    def _download_pdf(self, pdf_url: str) -> bytes:
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(pdf_url)
            response.raise_for_status()
            return response.content

    def _extract_from_pdf(
        self,
        pdf_bytes: bytes,
        prefer_grobid: bool,
    ) -> tuple[str, str, str | None]:
        if prefer_grobid and self._grobid_extractor is not None:
            try:
                content, source_type = self._grobid_extractor.extract(pdf_bytes)
                return content, source_type, None
            except Exception as exc:
                fallback_warning = f"GROBID extraction failed, fell back to PDF parsing: {exc}"
                content, source_type = self._pdf_extractor.extract(pdf_bytes)
                return content, source_type, fallback_warning
        content, source_type = self._pdf_extractor.extract(pdf_bytes)
        return content, source_type, None
