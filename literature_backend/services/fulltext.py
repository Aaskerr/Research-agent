from __future__ import annotations

import httpx

from literature_backend.schemas.fulltext import (
    FullTextDocument,
    FullTextResponse,
    IngestFullTextRequest,
    IngestFullTextResponse,
    IngestPdfItemResponse,
    IngestPdfRequest,
    IngestPdfResponse,
)
from literature_backend.schemas.upload import UploadPdfResponse
from literature_backend.services.chunking import TextChunker
from literature_backend.services.clients.unpaywall import UnpaywallClient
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
        unpaywall_client: UnpaywallClient | None = None,
    ) -> None:
        self.repository = repository
        self.chunker = chunker
        self.embedding_service = embedding_service
        self.timeout_seconds = timeout_seconds
        self.unpaywall_client = unpaywall_client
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

    def ingest_from_bytes(
        self,
        paper_id: str,
        pdf_bytes: bytes,
        prefer_grobid: bool = True,
        chunk_size: int = 1200,
        chunk_overlap: int = 150,
    ) -> UploadPdfResponse:
        warnings: list[str] = []
        content, source_type, warning = self._extract_from_pdf(
            pdf_bytes=pdf_bytes,
            prefer_grobid=prefer_grobid,
        )
        if warning:
            warnings.append(warning)

        chunks = self.chunker.split(
            paper_id=paper_id,
            content=content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        embeddings = (
            self.embedding_service.embed_texts([chunk.text for chunk in chunks])
            if chunks
            else []
        )
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk.embedding = embedding

        document = FullTextDocument(
            paper_id=paper_id,
            source_type=source_type,
            content=content,
            pdf_url=None,
            section_count=1,
            chunk_count=len(chunks),
        )
        self.repository.save_full_text(document, chunks)
        return UploadPdfResponse(
            paper_id=paper_id,
            source_type=source_type,
            chunk_count=len(chunks),
            warnings=warnings,
        )

    def ingest_pdf_batch(self, request: IngestPdfRequest) -> IngestPdfResponse:
        items: list[IngestPdfItemResponse] = []
        missing_paper_ids: list[str] = []
        warnings: list[str] = []
        for paper_id in request.paper_ids:
            paper = self.repository.get_paper(paper_id)
            if paper is None:
                missing_paper_ids.append(paper_id)
                continue
            pdf_url = paper.pdf_url
            item_warnings: list[str] = []
            if (
                pdf_url is None
                and paper.doi
                and self.unpaywall_client
                and self.unpaywall_client.enabled
            ):
                payload = self.unpaywall_client.lookup(paper.doi)
                if payload:
                    oa_location = payload.get("best_oa_location") or {}
                    resolved_url = oa_location.get("url_for_pdf") or oa_location.get("url")
                    if resolved_url:
                        pdf_url = resolved_url
                        paper = paper.model_copy(
                            update={
                                "pdf_url": resolved_url,
                                "url": oa_location.get("url") or paper.url,
                                "is_open_access": bool(payload.get("is_oa")),
                            }
                        )
                        self.repository.save_paper(paper)
                        item_warnings.append("Resolved PDF URL through Unpaywall.")
            if request.allow_open_access_only and not (paper.is_open_access or pdf_url):
                items.append(
                    IngestPdfItemResponse(
                        paper_id=paper_id,
                        status="skipped",
                        warnings=["No open-access PDF is available for this paper."],
                    )
                )
                continue
            if pdf_url is None:
                items.append(
                    IngestPdfItemResponse(
                        paper_id=paper_id,
                        status="skipped",
                        warnings=["No PDF URL is available for this paper."],
                    )
                )
                continue
            try:
                response = self.ingest(
                    IngestFullTextRequest(
                        paper_id=paper_id,
                        pdf_url=pdf_url,
                        prefer_grobid=request.prefer_grobid,
                        chunk_size=request.chunk_size,
                        chunk_overlap=request.chunk_overlap,
                    )
                )
                items.append(
                    IngestPdfItemResponse(
                        paper_id=paper_id,
                        status="ingested",
                        chunk_count=response.chunk_count,
                        warnings=item_warnings + response.warnings,
                    )
                )
            except Exception as exc:
                warning = f"{paper_id}: {exc}"
                warnings.append(warning)
                items.append(
                    IngestPdfItemResponse(
                        paper_id=paper_id,
                        status="failed",
                        warnings=item_warnings + [str(exc)],
                    )
                )
        return IngestPdfResponse(
            items=items,
            missing_paper_ids=missing_paper_ids,
            warnings=warnings,
        )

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
