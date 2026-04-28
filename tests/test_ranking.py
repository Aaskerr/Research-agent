from literature_backend.schemas.paper import Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.ranking import PaperRanker


def test_ranker_prefers_relevant_open_access_recent_paper() -> None:
    query = ParsedQuery(
        topic="multi-agent RAG for medical question answering",
        keywords=["multi-agent", "rag", "medical", "question", "answering"],
        must_have=["rag", "medical"],
    )
    papers = [
        Paper(
            id="paper_old",
            title="Unrelated Graph Study",
            year=2015,
            source="test",
        ),
        Paper(
            id="paper_new",
            title="Multi-agent RAG for Medical Question Answering",
            abstract="A retrieval augmented generation method for clinical QA.",
            year=2025,
            venue="TestConf",
            source="test",
            is_open_access=True,
            citation_count=30,
        ),
    ]

    results = PaperRanker().rank(papers, query, limit=2)

    assert results[0].paper.id == "paper_new"

