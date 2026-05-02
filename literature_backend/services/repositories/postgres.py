from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager

from literature_backend.schemas.fulltext import FullTextDocument, TextChunk
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.project import ProjectRecord
from literature_backend.schemas.search import SearchResponse
from literature_backend.schemas.summary import PaperSummary
from literature_backend.schemas.tracking import TrackingSubscription
from literature_backend.services.repositories.base import LiteratureRepository

try:  # pragma: no cover - exercised only when optional dependency is installed.
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None


class PostgresRepository(LiteratureRepository):
    def __init__(
        self,
        database_url: str,
        schema: str = "public",
        embedding_dimensions: int = 24,
    ) -> None:
        if psycopg is None:  # pragma: no cover
            raise RuntimeError("psycopg is required for the PostgreSQL repository")
        self.database_url = database_url
        self.schema = schema
        self.embedding_dimensions = embedding_dimensions
        self._init_schema()

    @contextmanager
    def _connection(self) -> Iterator[psycopg.Connection]:
        connection = psycopg.connect(self.database_url)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _init_schema(self) -> None:
        statements = [
            "CREATE EXTENSION IF NOT EXISTS vector",
            f"CREATE SCHEMA IF NOT EXISTS {self.schema}",
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.papers (
              paper_id TEXT PRIMARY KEY,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.runs (
              run_id TEXT PRIMARY KEY,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.summaries (
              paper_id TEXT PRIMARY KEY,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.projects (
              project_id TEXT PRIMARY KEY,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.tracking_subscriptions (
              subscription_id TEXT PRIMARY KEY,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.fulltext_documents (
              paper_id TEXT PRIMARY KEY,
              source_type TEXT NOT NULL,
              content TEXT NOT NULL,
              payload JSONB NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {self.schema}.paper_chunks (
              chunk_id TEXT PRIMARY KEY,
              paper_id TEXT NOT NULL
                REFERENCES {self.schema}.fulltext_documents(paper_id) ON DELETE CASCADE,
              content TEXT NOT NULL,
              section TEXT NULL,
              start_char INTEGER NOT NULL,
              end_char INTEGER NOT NULL,
              embedding vector({self.embedding_dimensions}) NULL,
              payload JSONB NOT NULL
            )
            """,
            (
                f"CREATE INDEX IF NOT EXISTS idx_{self.schema}_paper_chunks_paper_id "
                f"ON {self.schema}.paper_chunks (paper_id)"
            ),
        ]
        with self._connection() as connection:
            with connection.cursor() as cursor:
                for statement in statements:
                    cursor.execute(statement)

    def save_search_response(self, response: SearchResponse) -> None:
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    INSERT INTO {self.schema}.runs (run_id, payload)
                    VALUES (%s, %s::jsonb)
                    ON CONFLICT (run_id) DO UPDATE SET payload = EXCLUDED.payload
                    """,
                    (
                        response.run_id,
                        json.dumps(response.model_dump(mode="json"), ensure_ascii=False),
                    ),
                )
                for result in response.results:
                    self._save_paper(cursor, result.paper)

    def get_search_response(self, run_id: str) -> SearchResponse | None:
        payload = self._fetch_payload(
            f"SELECT payload FROM {self.schema}.runs WHERE run_id = %s",
            (run_id,),
        )
        return SearchResponse.model_validate(payload) if payload else None

    def get_paper(self, paper_id: str) -> Paper | None:
        payload = self._fetch_payload(
            f"SELECT payload FROM {self.schema}.papers WHERE paper_id = %s",
            (paper_id,),
        )
        return Paper.model_validate(payload) if payload else None

    def save_paper(self, paper: Paper) -> None:
        with self._connection() as connection:
            with connection.cursor() as cursor:
                self._save_paper(cursor, paper)

    def get_papers(self, paper_ids: list[str]) -> tuple[list[Paper], list[str]]:
        papers: list[Paper] = []
        missing: list[str] = []
        for paper_id in paper_ids:
            paper = self.get_paper(paper_id)
            if paper is None:
                missing.append(paper_id)
            else:
                papers.append(paper)
        return papers, missing

    def get_papers_for_run(self, run_id: str) -> list[Paper]:
        response = self.get_search_response(run_id)
        if response is None:
            raise KeyError(f"search run not found: {run_id}")
        return [item.paper for item in response.results]

    def save_summary(self, summary: PaperSummary) -> None:
        self._save_payload(
            f"""
            INSERT INTO {self.schema}.summaries (paper_id, payload)
            VALUES (%s, %s::jsonb)
            ON CONFLICT (paper_id) DO UPDATE SET payload = EXCLUDED.payload
            """,
            summary.paper_id,
            summary.model_dump(mode="json"),
        )

    def get_summary(self, paper_id: str) -> PaperSummary | None:
        payload = self._fetch_payload(
            f"SELECT payload FROM {self.schema}.summaries WHERE paper_id = %s",
            (paper_id,),
        )
        return PaperSummary.model_validate(payload) if payload else None

    def save_full_text(self, document: FullTextDocument, chunks: list[TextChunk]) -> None:
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    INSERT INTO {self.schema}.fulltext_documents (
                      paper_id, source_type, content, payload
                    )
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (paper_id) DO UPDATE
                    SET source_type = EXCLUDED.source_type,
                        content = EXCLUDED.content,
                        payload = EXCLUDED.payload
                    """,
                    (
                        document.paper_id,
                        document.source_type,
                        document.content,
                        json.dumps(document.model_dump(mode="json"), ensure_ascii=False),
                    ),
                )
                cursor.execute(
                    f"DELETE FROM {self.schema}.paper_chunks WHERE paper_id = %s",
                    (document.paper_id,),
                )
                for chunk in chunks:
                    vector_value = _vector_literal(chunk.embedding)
                    cursor.execute(
                        f"""
                        INSERT INTO {self.schema}.paper_chunks (
                          chunk_id,
                          paper_id,
                          content,
                          section,
                          start_char,
                          end_char,
                          embedding,
                          payload
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s::vector, %s::jsonb)
                        """,
                        (
                            chunk.id,
                            chunk.paper_id,
                            chunk.text,
                            chunk.section,
                            chunk.start_char,
                            chunk.end_char,
                            vector_value,
                            json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False),
                        ),
                    )

    def get_full_text(self, paper_id: str) -> FullTextDocument | None:
        payload = self._fetch_payload(
            f"SELECT payload FROM {self.schema}.fulltext_documents WHERE paper_id = %s",
            (paper_id,),
        )
        return FullTextDocument.model_validate(payload) if payload else None

    def get_chunks(self, paper_ids: list[str]) -> list[TextChunk]:
        if not paper_ids:
            return []
        placeholders = ", ".join(["%s"] * len(paper_ids))
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT payload
                    FROM {self.schema}.paper_chunks
                    WHERE paper_id IN ({placeholders})
                    ORDER BY paper_id, start_char
                    """,
                    tuple(paper_ids),
                )
                rows = cursor.fetchall()
        return [TextChunk.model_validate(row[0]) for row in rows]

    def similarity_search(
        self,
        query_embedding: list[float],
        paper_ids: list[str],
        limit: int,
    ) -> list[tuple[TextChunk, float]]:
        if not paper_ids:
            return []
        vector_value = _vector_literal(query_embedding)
        placeholders = ", ".join(["%s"] * len(paper_ids))
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT payload, 1 - (embedding <=> %s::vector) AS score
                    FROM {self.schema}.paper_chunks
                    WHERE paper_id IN ({placeholders})
                      AND embedding IS NOT NULL
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (vector_value, *paper_ids, vector_value, limit),
                )
                rows = cursor.fetchall()
        results = []
        for payload, score in rows:
            chunk = TextChunk.model_validate(payload)
            results.append((chunk, float(score)))
        return results

    def save_project(self, project: ProjectRecord) -> None:
        self._save_payload(
            f"""
            INSERT INTO {self.schema}.projects (project_id, payload)
            VALUES (%s, %s::jsonb)
            ON CONFLICT (project_id) DO UPDATE SET payload = EXCLUDED.payload
            """,
            project.id,
            project.model_dump(mode="json"),
        )

    def get_project(self, project_id: str) -> ProjectRecord | None:
        payload = self._fetch_payload(
            f"SELECT payload FROM {self.schema}.projects WHERE project_id = %s",
            (project_id,),
        )
        return ProjectRecord.model_validate(payload) if payload else None

    def save_tracking_subscription(self, subscription: TrackingSubscription) -> None:
        self._save_payload(
            f"""
            INSERT INTO {self.schema}.tracking_subscriptions (subscription_id, payload)
            VALUES (%s, %s::jsonb)
            ON CONFLICT (subscription_id) DO UPDATE SET payload = EXCLUDED.payload
            """,
            subscription.id,
            subscription.model_dump(mode="json"),
        )

    def get_tracking_subscription(self, subscription_id: str) -> TrackingSubscription | None:
        payload = self._fetch_payload(
            f"""
            SELECT payload
            FROM {self.schema}.tracking_subscriptions
            WHERE subscription_id = %s
            """,
            (subscription_id,),
        )
        return TrackingSubscription.model_validate(payload) if payload else None

    def list_tracking_subscriptions(self, active_only: bool = False) -> list[TrackingSubscription]:
        statement = f"SELECT payload FROM {self.schema}.tracking_subscriptions"
        parameters: tuple[object, ...] = ()
        if active_only:
            statement += " WHERE (payload->>'active')::boolean = true"
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(statement, parameters)
                rows = cursor.fetchall()
        return [TrackingSubscription.model_validate(row[0]) for row in rows]

    def _save_paper(self, cursor: psycopg.Cursor, paper: Paper) -> None:
        cursor.execute(
            f"""
            INSERT INTO {self.schema}.papers (paper_id, payload)
            VALUES (%s, %s::jsonb)
            ON CONFLICT (paper_id) DO UPDATE SET payload = EXCLUDED.payload
            """,
            (paper.id, json.dumps(paper.model_dump(mode="json"), ensure_ascii=False)),
        )

    def _save_payload(self, statement: str, primary_key: str, payload: dict) -> None:
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    statement,
                    (primary_key, json.dumps(payload, ensure_ascii=False)),
                )

    def _fetch_payload(self, statement: str, parameters: tuple[object, ...]) -> dict | None:
        with self._connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(statement, parameters)
                row = cursor.fetchone()
        return row[0] if row else None


def _vector_literal(values: list[float]) -> str:
    if not values:
        return "[]"
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"
