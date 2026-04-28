from __future__ import annotations

from abc import ABC, abstractmethod

from literature_backend.schemas.fulltext import FullTextDocument
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.summary import (
    Evidence,
    PaperSummary,
    SummarizeRequest,
    SummarizeResponse,
)
from literature_backend.services.llm import StructuredLLMClient
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.utils.text import short_sentence


class SummaryGenerator(ABC):
    @abstractmethod
    def generate(
        self,
        paper: Paper,
        document: FullTextDocument | None,
        summary_level: str,
    ) -> PaperSummary:
        """Produce a summary for the given paper."""


class HeuristicSummaryGenerator(SummaryGenerator):
    def generate(
        self,
        paper: Paper,
        document: FullTextDocument | None,
        summary_level: str,
    ) -> PaperSummary:
        base_text = document.content if document is not None else (paper.abstract or "")
        sentence = short_sentence(base_text or paper.title)
        problem = _infer_problem(paper, document)
        method = _infer_method(paper, document)
        findings = [sentence] if base_text else []
        evidence = []
        if base_text:
            evidence.append(
                Evidence(
                    claim=sentence,
                    source_section="full_text" if document else "abstract",
                    quote_or_paraphrase=short_sentence(base_text, max_chars=200),
                    page=None,
                )
            )
        return PaperSummary(
            paper_id=paper.id,
            one_sentence_summary=sentence,
            research_problem=problem,
            method=method,
            dataset_or_materials=None,
            main_findings=findings,
            limitations=[],
            relevance_to_user_query=None,
            evidence=evidence,
        )


class StructuredLLMSummaryGenerator(SummaryGenerator):
    def __init__(self, client: StructuredLLMClient) -> None:
        self.client = client

    def generate(
        self,
        paper: Paper,
        document: FullTextDocument | None,
        summary_level: str,
    ) -> PaperSummary:
        context = _summary_context(paper, document)
        payload = self.client.complete_json_schema(
            system_prompt=(
                "You are a literature-analysis assistant. "
                "Return a strictly valid JSON object that follows the schema."
            ),
            user_prompt=(
                f"Summary level: {summary_level}\n"
                f"Paper metadata:\nTitle: {paper.title}\n"
                f"Abstract: {paper.abstract or 'N/A'}\n\n"
                f"Available content:\n{context}"
            ),
            schema=_summary_schema(),
        )
        return PaperSummary(
            paper_id=paper.id,
            one_sentence_summary=payload["one_sentence_summary"],
            research_problem=payload.get("research_problem"),
            method=payload.get("method"),
            dataset_or_materials=payload.get("dataset_or_materials"),
            main_findings=payload.get("main_findings", []),
            limitations=payload.get("limitations", []),
            relevance_to_user_query=payload.get("relevance_to_user_query"),
            evidence=[
                Evidence(
                    claim=item["claim"],
                    source_section=item["source_section"],
                    quote_or_paraphrase=item["quote_or_paraphrase"],
                    page=item.get("page"),
                )
                for item in payload.get("evidence", [])
            ],
        )


class SummarizerService:
    def __init__(
        self,
        repository: LiteratureRepository,
        heuristic_generator: SummaryGenerator | None = None,
        llm_generator: SummaryGenerator | None = None,
        summary_provider: str = "auto",
    ) -> None:
        self.repository = repository
        self.heuristic_generator = heuristic_generator or HeuristicSummaryGenerator()
        self.llm_generator = llm_generator
        self.summary_provider = summary_provider

    def summarize(self, request: SummarizeRequest) -> SummarizeResponse:
        papers, missing = self.repository.get_papers(request.paper_ids)
        warnings: list[str] = []
        summaries: list[PaperSummary] = []
        for paper in papers:
            summary, warning = self._summarize_paper(
                paper=paper,
                summary_level=request.summary_level,
                prefer_llm=request.prefer_llm,
            )
            summaries.append(summary)
            if warning:
                warnings.append(warning)
        for summary in summaries:
            self.repository.save_summary(summary)
        return SummarizeResponse(summaries=summaries, missing_paper_ids=missing, warnings=warnings)

    def get_or_create_summary(self, paper: Paper) -> PaperSummary:
        summary = self.repository.get_summary(paper.id)
        if summary is not None:
            return summary
        summary, _warning = self._summarize_paper(
            paper=paper,
            summary_level="brief",
            prefer_llm=self.summary_provider != "heuristic",
        )
        self.repository.save_summary(summary)
        return summary

    def _summarize_paper(
        self,
        paper: Paper,
        summary_level: str,
        prefer_llm: bool,
    ) -> tuple[PaperSummary, str | None]:
        document = self.repository.get_full_text(paper.id)
        if self._should_use_llm(prefer_llm):
            try:
                return self.llm_generator.generate(paper, document, summary_level), None  # type: ignore[union-attr]
            except Exception as exc:
                if self.summary_provider == "llm":
                    raise
                summary = self.heuristic_generator.generate(paper, document, summary_level)
                warning = (
                    f"LLM summary failed for {paper.id}, "
                    f"fell back to heuristic summary: {exc}"
                )
                return summary, warning
        return self.heuristic_generator.generate(paper, document, summary_level), None

    def _should_use_llm(self, prefer_llm: bool) -> bool:
        if not prefer_llm or self.llm_generator is None:
            return False
        return self.summary_provider in {"auto", "llm"}


def _infer_problem(paper: Paper, document: FullTextDocument | None) -> str | None:
    if document is not None and document.content:
        return short_sentence(document.content, max_chars=180)
    if paper.abstract:
        return short_sentence(paper.abstract, max_chars=180)
    return f"The paper is about: {paper.title}"


def _infer_method(paper: Paper, document: FullTextDocument | None) -> str | None:
    text = " ".join(
        filter(
            None,
            [
                paper.title,
                paper.abstract or "",
                document.content if document is not None else "",
            ],
        )
    ).casefold()
    if "retrieval" in text or "rag" in text:
        return "retrieval-augmented generation"
    if "agent" in text:
        return "agent-based method"
    if "survey" in text or "review" in text:
        return "survey or review"
    if "benchmark" in text or "evaluation" in text:
        return "benchmarking or evaluation"
    return "not_available"


def _summary_context(paper: Paper, document: FullTextDocument | None) -> str:
    if document is not None:
        return document.content[:8000]
    return (paper.abstract or paper.title)[:4000]


def _summary_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "one_sentence_summary": {"type": "string"},
            "research_problem": {"type": ["string", "null"]},
            "method": {"type": ["string", "null"]},
            "dataset_or_materials": {"type": ["string", "null"]},
            "main_findings": {"type": "array", "items": {"type": "string"}},
            "limitations": {"type": "array", "items": {"type": "string"}},
            "relevance_to_user_query": {"type": ["number", "null"]},
            "evidence": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "claim": {"type": "string"},
                        "source_section": {"type": "string"},
                        "quote_or_paraphrase": {"type": "string"},
                        "page": {"type": ["integer", "null"]},
                    },
                    "required": ["claim", "source_section", "quote_or_paraphrase", "page"],
                },
            },
        },
        "required": [
            "one_sentence_summary",
            "research_problem",
            "method",
            "dataset_or_materials",
            "main_findings",
            "limitations",
            "relevance_to_user_query",
            "evidence",
        ],
    }
