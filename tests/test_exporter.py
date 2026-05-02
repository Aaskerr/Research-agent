from literature_backend.schemas.export import ExportRequest
from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery, SearchResponse, SearchResultItem
from literature_backend.services.exporter import ExportService
from literature_backend.services.storage import InMemoryRepository
from literature_backend.services.summarizer import SummarizerService
from literature_backend.services.synthesizer import SynthesisService


def test_exporter_outputs_bibtex_from_run() -> None:
    repository = InMemoryRepository()
    paper = Paper(
        id="paper_1",
        title="A Literature Agent",
        authors=[Author(name="Alice Zhang")],
        year=2026,
        venue="AgentConf",
        doi="10.1000/agent",
        source="test",
    )
    repository.save_search_response(
        SearchResponse(
            run_id="run_1",
            query="literature agent",
            parsed_query=ParsedQuery(topic="literature agent"),
            sources=["test"],
            results=[
                SearchResultItem(
                    paper=paper,
                    relevance_score=1,
                    reason="test",
                    rank=1,
                )
            ],
        )
    )
    summarizer = SummarizerService(repository)
    exporter = ExportService(repository, SynthesisService(repository, summarizer))

    response = exporter.export(ExportRequest(run_id="run_1", format="bibtex"))

    assert "@article" in response.content
    assert "10.1000/agent" in response.content


def test_exporter_outputs_zotero_json() -> None:
    repository = InMemoryRepository()
    paper = Paper(
        id="paper_2",
        title="A Zotero Export",
        authors=[Author(name="Bob Wang")],
        year=2025,
        venue="Open Review",
        doi="10.1000/zotero",
        source="test",
    )
    repository.save_paper(paper)
    summarizer = SummarizerService(repository)
    exporter = ExportService(repository, SynthesisService(repository, summarizer))

    response = exporter.export(ExportRequest(paper_ids=["paper_2"], format="zotero_json"))

    assert '"itemType": "journalArticle"' in response.content
    assert '"DOI": "10.1000/zotero"' in response.content
