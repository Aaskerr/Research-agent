from __future__ import annotations

from literature_backend.schemas.enrich import EnrichRequest, EnrichResponse, EnrichResult
from literature_backend.schemas.paper import Paper
from literature_backend.services.clients.crossref import CrossrefClient
from literature_backend.services.clients.europe_pmc import EuropePmcClient
from literature_backend.services.clients.pubmed import PubMedClient
from literature_backend.services.clients.unpaywall import UnpaywallClient
from literature_backend.services.repositories.base import LiteratureRepository


class EnrichmentService:
    def __init__(
        self,
        repository: LiteratureRepository,
        crossref_client: CrossrefClient,
        pubmed_client: PubMedClient,
        europe_pmc_client: EuropePmcClient,
        unpaywall_client: UnpaywallClient | None = None,
    ) -> None:
        self.repository = repository
        self.crossref_client = crossref_client
        self.pubmed_client = pubmed_client
        self.europe_pmc_client = europe_pmc_client
        self.unpaywall_client = unpaywall_client

    async def enrich(self, request: EnrichRequest) -> EnrichResponse:
        papers, missing = self.repository.get_papers(request.paper_ids)
        warnings: list[str] = []
        results: list[EnrichResult] = []
        for paper in papers:
            try:
                result = await self._enrich_paper(paper, request)
                self.repository.save_paper(result.paper)
                results.append(result)
            except Exception as exc:
                warnings.append(f"{paper.id}: {exc}")
        return EnrichResponse(results=results, missing_paper_ids=missing, warnings=warnings)

    async def _enrich_paper(self, paper: Paper, request: EnrichRequest) -> EnrichResult:
        merged = paper
        updated_fields: list[str] = []
        sources_checked: list[str] = []

        if request.include_search_backfill:
            for source_name, fetcher in [
                ("crossref", self.crossref_client.enrich),
                ("pubmed", self.pubmed_client.enrich),
                ("europe_pmc", self.europe_pmc_client.enrich),
            ]:
                candidate = await fetcher(merged)
                sources_checked.append(source_name)
                if candidate is not None:
                    merged, changed_fields = _merge_paper(merged, candidate)
                    updated_fields.extend(changed_fields)

        if (
            request.include_oa_lookup
            and merged.doi
            and self.unpaywall_client
            and self.unpaywall_client.enabled
        ):
            payload = self.unpaywall_client.lookup(merged.doi)
            sources_checked.append("unpaywall")
            if payload:
                merged, changed_fields = _apply_unpaywall(merged, payload)
                updated_fields.extend(changed_fields)

        unique_updated = list(dict.fromkeys(updated_fields))
        unique_sources = list(dict.fromkeys(sources_checked))
        return EnrichResult(
            paper=merged,
            updated_fields=unique_updated,
            sources_checked=unique_sources,
        )


def _merge_paper(base: Paper, candidate: Paper) -> tuple[Paper, list[str]]:
    update: dict[str, object] = {}
    updated_fields: list[str] = []
    for field in [
        "doi",
        "arxiv_id",
        "pmid",
        "abstract",
        "year",
        "venue",
        "url",
        "pdf_url",
        "citation_count",
    ]:
        base_value = getattr(base, field)
        candidate_value = getattr(candidate, field)
        if _should_replace(base_value, candidate_value):
            update[field] = candidate_value
            updated_fields.append(field)

    if candidate.authors and len(candidate.authors) > len(base.authors):
        update["authors"] = candidate.authors
        updated_fields.append("authors")
    if candidate.keywords and len(candidate.keywords) > len(base.keywords):
        update["keywords"] = candidate.keywords
        updated_fields.append("keywords")

    merged_source_ids = dict(base.source_ids)
    merged_source_ids.update({key: value for key, value in candidate.source_ids.items() if value})
    if merged_source_ids != base.source_ids:
        update["source_ids"] = merged_source_ids
        updated_fields.append("source_ids")

    merged_sources = list(
        dict.fromkeys(
            (base.source or "").split(",") + (candidate.source or "").split(",")
        )
    )
    normalized_sources = [source for source in merged_sources if source]
    merged_source = ",".join(normalized_sources)
    if merged_source and merged_source != base.source:
        update["source"] = merged_source
        updated_fields.append("source")

    if candidate.is_open_access and not base.is_open_access:
        update["is_open_access"] = True
        updated_fields.append("is_open_access")

    return base.model_copy(update=update), updated_fields


def _apply_unpaywall(base: Paper, payload: dict) -> tuple[Paper, list[str]]:
    update: dict[str, object] = {}
    updated_fields: list[str] = []
    oa_location = payload.get("best_oa_location") or {}
    pdf_url = oa_location.get("url_for_pdf") or oa_location.get("url")
    if _should_replace(base.pdf_url, pdf_url):
        update["pdf_url"] = pdf_url
        updated_fields.append("pdf_url")
    if _should_replace(base.url, oa_location.get("url")):
        update["url"] = oa_location.get("url")
        updated_fields.append("url")
    if payload.get("is_oa") and not base.is_open_access:
        update["is_open_access"] = True
        updated_fields.append("is_open_access")
    return base.model_copy(update=update), updated_fields


def _should_replace(current: object, candidate: object) -> bool:
    if candidate in (None, "", [], {}):
        return False
    return current in (None, "", [], {})
