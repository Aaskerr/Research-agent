from literature_backend.schemas.fulltext import FullTextDocument
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.summary import SummarizeRequest
from literature_backend.services.storage import InMemoryRepository
from literature_backend.services.summarizer import (
    HeuristicSummaryGenerator,
    StructuredLLMSummaryGenerator,
    SummarizerService,
)


class FakeStructuredClient:
    def complete_json_schema(self, system_prompt: str, user_prompt: str, schema: dict) -> dict:
        assert "strictly valid JSON object" in system_prompt
        assert "Clinical Agents for RAG" in user_prompt
        assert schema["type"] == "object"
        return {
            "one_sentence_summary": "The paper presents a clinical multi-agent RAG workflow.",
            "research_problem": "Reliable medical question answering requires grounded evidence.",
            "method": "multi-agent retrieval-augmented generation",
            "dataset_or_materials": "clinical guidelines and benchmark QA sets",
            "main_findings": ["The workflow improves evidence grounding."],
            "limitations": ["External validation remains limited."],
            "relevance_to_user_query": 0.92,
            "evidence": [
                {
                    "claim": "The workflow improves evidence grounding.",
                    "source_section": "abstract",
                    "quote_or_paraphrase": "The method improves grounded evidence usage.",
                    "page": None,
                }
            ],
        }


def test_summarizer_prefers_structured_llm_when_available() -> None:
    repository = InMemoryRepository()
    paper = Paper(
        id="paper_1",
        title="Clinical Agents for RAG",
        abstract="A multi-agent workflow improves grounded medical QA.",
        source="test",
    )
    repository._papers[paper.id] = paper  # noqa: SLF001 - lightweight unit setup for the in-memory store.
    repository.save_full_text(
        FullTextDocument(
            paper_id=paper.id,
            source_type="manual",
            content="A multi-agent workflow improves grounded medical QA with guidelines.",
            chunk_count=0,
        ),
        [],
    )

    service = SummarizerService(
        repository=repository,
        heuristic_generator=HeuristicSummaryGenerator(),
        llm_generator=StructuredLLMSummaryGenerator(FakeStructuredClient()),  # type: ignore[arg-type]
        summary_provider="auto",
    )

    response = service.summarize(SummarizeRequest(paper_ids=["paper_1"], prefer_llm=True))

    assert not response.warnings
    assert response.summaries[0].method == "multi-agent retrieval-augmented generation"
    assert response.summaries[0].main_findings == ["The workflow improves evidence grounding."]
