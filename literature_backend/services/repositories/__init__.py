from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.repositories.memory import InMemoryRepository
from literature_backend.services.repositories.postgres import PostgresRepository

__all__ = ["InMemoryRepository", "LiteratureRepository", "PostgresRepository"]
