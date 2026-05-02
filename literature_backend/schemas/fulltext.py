from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl, model_validator


class TextChunk(BaseModel):
    id: str
    paper_id: str
    text: str
    section: str | None = None
    start_char: int = 0
    end_char: int = 0
    embedding: list[float] = Field(default_factory=list)


class FullTextDocument(BaseModel):
    paper_id: str
    source_type: str
    content: str
    pdf_url: HttpUrl | None = None
    section_count: int = 1
    chunk_count: int = 0


class IngestFullTextRequest(BaseModel):
    paper_id: str
    pdf_url: HttpUrl | None = None
    content: str | None = None
    prefer_grobid: bool = True
    chunk_size: int = Field(default=1200, ge=200, le=4000)
    chunk_overlap: int = Field(default=150, ge=0, le=1000)

    @model_validator(mode="after")
    def validate_content_source(self) -> IngestFullTextRequest:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


class IngestFullTextResponse(BaseModel):
    paper_id: str
    source_type: str
    chunk_count: int
    warnings: list[str] = Field(default_factory=list)


class IngestPdfRequest(BaseModel):
    paper_ids: list[str] = Field(min_length=1)
    allow_open_access_only: bool = True
    prefer_grobid: bool = True
    chunk_size: int = Field(default=1200, ge=200, le=4000)
    chunk_overlap: int = Field(default=150, ge=0, le=1000)

    @model_validator(mode="after")
    def validate_content_source(self) -> IngestPdfRequest:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


class IngestPdfItemResponse(BaseModel):
    paper_id: str
    status: str
    chunk_count: int = 0
    warnings: list[str] = Field(default_factory=list)


class IngestPdfResponse(BaseModel):
    items: list[IngestPdfItemResponse] = Field(default_factory=list)
    missing_paper_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class FullTextResponse(BaseModel):
    document: FullTextDocument
    chunks: list[TextChunk] = Field(default_factory=list)
