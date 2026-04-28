from literature_backend.schemas.paper import Paper
from literature_backend.schemas.search import ParsedQuery, SearchResponse, SearchResultItem
from literature_backend.services.repositories import postgres as postgres_module


class FakeCursor:
    def __init__(self, statements: list[tuple[str, tuple | None]]) -> None:
        self.statements = statements
        self._rows: list[tuple] = []

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, statement: str, parameters: tuple | None = None) -> None:
        self.statements.append((statement, parameters))

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        return self._rows


class FakeConnection:
    def __init__(self, statements: list[tuple[str, tuple | None]]) -> None:
        self.statements = statements

    def cursor(self) -> FakeCursor:
        return FakeCursor(self.statements)

    def commit(self) -> None:
        return None

    def close(self) -> None:
        return None


class FakePsycopg:
    def __init__(self) -> None:
        self.statements: list[tuple[str, tuple | None]] = []

    def connect(self, database_url: str) -> FakeConnection:
        assert database_url == "postgresql://test"
        return FakeConnection(self.statements)


def test_postgres_repository_initializes_schema_and_persists_runs(monkeypatch) -> None:
    fake_driver = FakePsycopg()
    monkeypatch.setattr(postgres_module, "psycopg", fake_driver)

    repository = postgres_module.PostgresRepository(
        database_url="postgresql://test",
        schema="literature",
        embedding_dimensions=8,
    )
    repository.save_search_response(
        SearchResponse(
            run_id="run_1",
            query="rag",
            parsed_query=ParsedQuery(topic="rag"),
            sources=["test"],
            results=[
                SearchResultItem(
                    paper=Paper(id="paper_1", title="RAG Paper", source="test"),
                    relevance_score=1.0,
                    reason="seed",
                    rank=1,
                )
            ],
        )
    )

    statements = "\n".join(statement for statement, _parameters in fake_driver.statements)
    assert "CREATE EXTENSION IF NOT EXISTS vector" in statements
    assert "CREATE TABLE IF NOT EXISTS literature.paper_chunks" in statements
    assert "vector(8)" in statements
    assert "INSERT INTO literature.runs" in statements
