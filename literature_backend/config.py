from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_env_path = Path(".env")
if not _env_path.is_file():
    _env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Literature Research Backend")
    enable_demo_source: bool = _get_bool("APP_ENABLE_DEMO_SOURCE", False)
    repository_backend: str = os.getenv("REPOSITORY_BACKEND", "memory").strip().lower()
    database_url: str | None = os.getenv("DATABASE_URL") or None
    database_schema: str = os.getenv("DATABASE_SCHEMA", "public")
    default_sources: list[str] = None  # type: ignore[assignment]
    crossref_mailto: str | None = os.getenv("CROSSREF_MAILTO") or None
    ncbi_api_key: str | None = os.getenv("NCBI_API_KEY") or None
    semantic_scholar_api_key: str | None = os.getenv("SEMANTIC_SCHOLAR_API_KEY") or None
    unpaywall_email: str | None = os.getenv("UNPAYWALL_EMAIL") or None
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "15"))
    grobid_url: str | None = os.getenv("GROBID_URL") or None
    grobid_timeout_seconds: float = float(os.getenv("GROBID_TIMEOUT_SECONDS", "60"))
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "deterministic").strip().lower()
    embedding_dimensions: int = int(os.getenv("EMBEDDING_DIMENSIONS", "24"))
    embedding_api_base_url: str | None = os.getenv("EMBEDDING_API_BASE_URL") or None
    embedding_api_key: str | None = os.getenv("EMBEDDING_API_KEY") or None
    embedding_model: str | None = os.getenv("EMBEDDING_MODEL") or None
    summary_provider: str = os.getenv("SUMMARY_PROVIDER", "auto").strip().lower()
    llm_api_base_url: str | None = os.getenv("LLM_API_BASE_URL") or None
    llm_api_key: str | None = os.getenv("LLM_API_KEY") or None
    llm_model: str | None = os.getenv("LLM_MODEL") or None
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))
    rag_context_limit: int = int(os.getenv("RAG_CONTEXT_LIMIT", "6"))
    redis_url: str | None = os.getenv("REDIS_URL") or None
    celery_task_always_eager: bool = _get_bool("CELERY_TASK_ALWAYS_EAGER", False)
    zotero_api_key: str | None = os.getenv("ZOTERO_API_KEY") or None
    zotero_library_id: str | None = os.getenv("ZOTERO_LIBRARY_ID") or None
    zotero_library_type: str = os.getenv("ZOTERO_LIBRARY_TYPE", "users").strip().lower()
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))

    def __post_init__(self) -> None:
        if self.default_sources is None:
            object.__setattr__(
                self,
                "default_sources",
                _get_list("DEFAULT_SOURCES", ["openalex", "semantic_scholar", "arxiv"]),
            )
        if self.repository_backend not in {"memory", "postgres"}:
            object.__setattr__(self, "repository_backend", "memory")
        if self.embedding_dimensions < 4:
            object.__setattr__(self, "embedding_dimensions", 24)
        if self.summary_provider not in {"auto", "heuristic", "llm"}:
            object.__setattr__(self, "summary_provider", "auto")
        if self.zotero_library_type not in {"users", "groups"}:
            object.__setattr__(self, "zotero_library_type", "users")
        if self.max_upload_size_mb < 1:
            object.__setattr__(self, "max_upload_size_mb", 5)


settings = Settings()
