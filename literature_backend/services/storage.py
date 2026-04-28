from __future__ import annotations

from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.repositories.memory import InMemoryRepository

__all__ = ["InMemoryRepository", "LiteratureRepository"]
