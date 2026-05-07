from __future__ import annotations

import csv
import io
import json
import re
from typing import TYPE_CHECKING

from literature_backend.schemas.export import ExportRequest, ExportResponse
from literature_backend.schemas.paper import Paper
from literature_backend.schemas.synthesis import SynthesisRequest
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.synthesizer import SynthesisService

if TYPE_CHECKING:
    from literature_backend.services.downloads import DownloadService


class ExportService:
    def __init__(
        self,
        repository: LiteratureRepository,
        synthesis_service: SynthesisService,
        download_service: DownloadService | None = None,
    ) -> None:
        self.repository = repository
        self.synthesis_service = synthesis_service
        self.download_service = download_service

    def export(self, request: ExportRequest, base_url: str = "") -> ExportResponse:
        papers = self._resolve_papers(request)
        if request.format == "markdown":
            content = self._markdown(papers, request)
            media_type = "text/markdown; charset=utf-8"
        elif request.format == "csv":
            content = self._csv(papers)
            media_type = "text/csv; charset=utf-8"
        elif request.format == "bibtex":
            content = self._bibtex(papers)
            media_type = "application/x-bibtex; charset=utf-8"
        elif request.format == "ris":
            content = self._ris(papers)
            media_type = "application/x-research-info-systems; charset=utf-8"
        elif request.format == "zotero_json":
            content = self._zotero_json(papers)
            media_type = "application/json; charset=utf-8"
        else:
            content = self._json(papers)
            media_type = "application/json; charset=utf-8"

        download_url: str | None = None
        if request.save_download and self.download_service is not None:
            try:
                safe_name, _, _, _ = self.download_service.save(
                    filename=f"literature_export.{request.format}",
                    content=content,
                    media_type=media_type,
                )
                if base_url:
                    download_url = f"{base_url}/v1/downloads/{safe_name}"
            except ValueError:
                pass

        return ExportResponse(
            filename=f"literature_export.{request.format}",
            media_type=media_type,
            content=content,
            download_url=download_url,
            warnings=[],
        )

    def _resolve_papers(self, request: ExportRequest) -> list[Paper]:
        if request.paper_ids:
            papers, missing = self.repository.get_papers(request.paper_ids)
            if missing:
                raise KeyError(f"paper ids not found: {', '.join(missing)}")
            return papers
        if request.run_id:
            return self.repository.get_papers_for_run(request.run_id)
        raise KeyError("run_id or paper_ids is required")

    def _markdown(self, papers: list[Paper], request: ExportRequest) -> str:
        lines = ["# Literature Export", ""]
        lines.append("| Rank | Title | Year | Venue | DOI | URL |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for index, paper in enumerate(papers, start=1):
            lines.append(
                "| {rank} | {title} | {year} | {venue} | {doi} | {url} |".format(
                    rank=index,
                    title=_escape_table(paper.title),
                    year=paper.year or "",
                    venue=_escape_table(paper.venue or ""),
                    doi=paper.doi or "",
                    url=str(paper.url or ""),
                )
            )
        if request.include_synthesis:
            response = self.synthesis_service.synthesize(
                SynthesisRequest(paper_ids=[paper.id for paper in papers])
            )
            lines.extend(["", response.markdown])
        return "\n".join(lines).strip() + "\n"

    def _csv(self, papers: list[Paper]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "id",
                "title",
                "authors",
                "year",
                "venue",
                "doi",
                "arxiv_id",
                "pmid",
                "url",
                "pdf_url",
                "citation_count",
                "source",
            ],
        )
        writer.writeheader()
        for paper in papers:
            writer.writerow(
                {
                    "id": paper.id,
                    "title": paper.title,
                    "authors": "; ".join(author.name for author in paper.authors),
                    "year": paper.year or "",
                    "venue": paper.venue or "",
                    "doi": paper.doi or "",
                    "arxiv_id": paper.arxiv_id or "",
                    "pmid": paper.pmid or "",
                    "url": str(paper.url or ""),
                    "pdf_url": str(paper.pdf_url or ""),
                    "citation_count": paper.citation_count or "",
                    "source": paper.source,
                }
            )
        return output.getvalue()

    def _bibtex(self, papers: list[Paper]) -> str:
        entries: list[str] = []
        for paper in papers:
            key = _bibtex_key(paper)
            fields = {
                "title": paper.title,
                "author": " and ".join(author.name for author in paper.authors),
                "year": str(paper.year or ""),
                "journal": paper.venue or "",
                "doi": paper.doi or "",
                "url": str(paper.url or ""),
            }
            body = ",\n".join(
                f"  {field} = {{{_escape_bibtex(value)}}}"
                for field, value in fields.items()
                if value
            )
            entries.append(f"@article{{{key},\n{body}\n}}")
        return "\n\n".join(entries) + ("\n" if entries else "")

    def _ris(self, papers: list[Paper]) -> str:
        lines: list[str] = []
        for paper in papers:
            lines.append("TY  - JOUR")
            lines.append(f"TI  - {paper.title}")
            for author in paper.authors:
                lines.append(f"AU  - {author.name}")
            if paper.year:
                lines.append(f"PY  - {paper.year}")
            if paper.venue:
                lines.append(f"JO  - {paper.venue}")
            if paper.doi:
                lines.append(f"DO  - {paper.doi}")
            if paper.url:
                lines.append(f"UR  - {paper.url}")
            lines.append("ER  -")
            lines.append("")
        return "\n".join(lines)

    def _json(self, papers: list[Paper]) -> str:
        return json.dumps(
            [paper.model_dump(mode="json") for paper in papers],
            ensure_ascii=False,
            indent=2,
        )

    def _zotero_json(self, papers: list[Paper]) -> str:
        items = []
        for paper in papers:
            items.append(
                {
                    "itemType": "journalArticle",
                    "title": paper.title,
                    "creators": [
                        {
                            "creatorType": "author",
                            "name": author.name,
                        }
                        for author in paper.authors
                    ],
                    "abstractNote": paper.abstract or "",
                    "publicationTitle": paper.venue or "",
                    "date": str(paper.year) if paper.year else "",
                    "DOI": paper.doi or "",
                    "url": str(paper.url or ""),
                    "tags": [{"tag": keyword} for keyword in paper.keywords],
                    "extra": f"paper_id: {paper.id}",
                }
            )
        return json.dumps(items, ensure_ascii=False, indent=2)


def _escape_table(value: str) -> str:
    return value.replace("|", "\\|")


def _escape_bibtex(value: str) -> str:
    return value.replace("{", "\\{").replace("}", "\\}")


def _bibtex_key(paper: Paper) -> str:
    first_author = paper.authors[0].name.split()[-1] if paper.authors else "unknown"
    base = f"{first_author}{paper.year or 'nd'}{paper.title[:24]}"
    return re.sub(r"[^A-Za-z0-9_:-]", "", base)
