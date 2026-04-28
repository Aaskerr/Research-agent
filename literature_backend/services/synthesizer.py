from __future__ import annotations

from collections import defaultdict

from literature_backend.schemas.summary import PaperSummary
from literature_backend.schemas.synthesis import MethodCluster, SynthesisRequest, SynthesisResponse
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.summarizer import SummarizerService


class SynthesisService:
    def __init__(self, repository: LiteratureRepository, summarizer: SummarizerService) -> None:
        self.repository = repository
        self.summarizer = summarizer

    def synthesize(self, request: SynthesisRequest) -> SynthesisResponse:
        papers, missing = self.repository.get_papers(request.paper_ids)
        summaries = [self.summarizer.get_or_create_summary(paper) for paper in papers]
        clusters = _cluster_by_method(summaries)
        markdown = _to_markdown(summaries, clusters, request.focus)
        gaps = _research_gaps(summaries)
        return SynthesisResponse(
            title="Literature Synthesis",
            overview=(
                f"Synthesized {len(summaries)} papers"
                + (f" with focus on {request.focus}." if request.focus else ".")
            ),
            method_clusters=clusters,
            research_gaps=gaps,
            summaries=summaries,
            markdown=markdown,
            missing_paper_ids=missing,
        )


def _cluster_by_method(summaries: list[PaperSummary]) -> list[MethodCluster]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for summary in summaries:
        grouped[summary.method or "not_available"].append(summary.paper_id)
    return [
        MethodCluster(
            name=method,
            paper_ids=paper_ids,
            rationale=f"Grouped by inferred method: {method}",
        )
        for method, paper_ids in sorted(grouped.items())
    ]


def _research_gaps(summaries: list[PaperSummary]) -> list[str]:
    gaps: list[str] = []
    if any(not summary.dataset_or_materials for summary in summaries):
        gaps.append("Dataset and material descriptions are missing for some papers.")
    if any(not summary.limitations for summary in summaries):
        gaps.append("Limitations are not consistently available from metadata-only summaries.")
    if not summaries:
        gaps.append("No papers were available for synthesis.")
    return gaps


def _to_markdown(
    summaries: list[PaperSummary],
    clusters: list[MethodCluster],
    focus: str | None,
) -> str:
    lines = ["# Literature Synthesis", ""]
    if focus:
        lines.extend([f"Focus: {focus}", ""])
    lines.extend(["## Method Clusters", ""])
    for cluster in clusters:
        lines.append(f"- {cluster.name}: {', '.join(cluster.paper_ids)}")
    lines.extend(["", "## Paper Summaries", ""])
    for summary in summaries:
        lines.append(f"- `{summary.paper_id}`: {summary.one_sentence_summary}")
    return "\n".join(lines).strip() + "\n"
