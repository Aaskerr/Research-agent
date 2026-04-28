from __future__ import annotations

from abc import ABC, abstractmethod

from literature_backend.schemas.paper import Paper
from literature_backend.schemas.search import ParsedQuery


class LiteratureClient(ABC):
    source_name: str

    @abstractmethod
    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        """Search a scholarly source and return normalized papers."""

