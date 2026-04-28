from __future__ import annotations

import io
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod

import httpx
from pypdf import PdfReader


class PdfTextExtractor(ABC):
    @abstractmethod
    def extract(self, pdf_bytes: bytes) -> tuple[str, str]:
        """Return extracted text and the extraction source type."""


class PypdfExtractor(PdfTextExtractor):
    def extract(self, pdf_bytes: bytes) -> tuple[str, str]:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text_parts = [page.extract_text() or "" for page in reader.pages]
        content = "\n".join(part.strip() for part in text_parts if part.strip())
        if not content:
            raise ValueError("No text could be extracted from the PDF")
        return content, "pdf"


class GrobidClient(PdfTextExtractor):
    def __init__(self, base_url: str, timeout_seconds: float = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def extract(self, pdf_bytes: bytes) -> tuple[str, str]:
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/api/processFulltextDocument",
                files={"input": ("paper.pdf", pdf_bytes, "application/pdf")},
            )
            response.raise_for_status()
        return _tei_to_text(response.text), "grobid"


def _tei_to_text(xml_text: str) -> str:
    root = ET.fromstring(xml_text)
    lines: list[str] = []
    for element in root.iter():
        if element.text and element.text.strip():
            lines.append(element.text.strip())
    content = "\n".join(lines)
    if not content:
        raise ValueError("GROBID returned empty content")
    return content
