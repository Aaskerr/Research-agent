import asyncio

from literature_backend.schemas.enrich import EnrichRequest
from literature_backend.schemas.paper import Author, Paper
from literature_backend.services.enricher import EnrichmentService
from literature_backend.services.storage import InMemoryRepository


class FakeMetadataClient:
    def __init__(self, paper: Paper | None) -> None:
        self.paper = paper

    async def enrich(self, paper: Paper) -> Paper | None:  # noqa: ARG002
        return self.paper


class FakeUnpaywallClient:
    enabled = True

    def lookup(self, doi: str) -> dict | None:  # noqa: ARG002
        return {
            "is_oa": True,
            "best_oa_location": {
                "url": "https://example.org/paper",
                "url_for_pdf": "https://example.org/paper.pdf",
            },
        }


def test_enrichment_service_merges_metadata_and_oa_links() -> None:
    repository = InMemoryRepository()
    seed = Paper(
        id="paper_1",
        title="Clinical Retrieval Agents",
        authors=[Author(name="Alice Zhang")],
        source="openalex",
    )
    repository.save_paper(seed)

    service = EnrichmentService(
        repository=repository,
        crossref_client=FakeMetadataClient(
            Paper(
                id="paper_x",
                title=seed.title,
                authors=seed.authors,
                source="crossref",
                doi="10.1000/example",
                venue="Agent Journal",
                citation_count=12,
            )
        ),  # type: ignore[arg-type]
        pubmed_client=FakeMetadataClient(
            Paper(
                id="paper_y",
                title=seed.title,
                authors=seed.authors,
                source="pubmed",
                pmid="123456",
                abstract="A grounded clinical retrieval workflow.",
            )
        ),  # type: ignore[arg-type]
        europe_pmc_client=FakeMetadataClient(None),  # type: ignore[arg-type]
        unpaywall_client=FakeUnpaywallClient(),  # type: ignore[arg-type]
    )

    response = asyncio.run(service.enrich(EnrichRequest(paper_ids=["paper_1"])))

    assert not response.missing_paper_ids
    result = response.results[0]
    assert result.paper.doi == "10.1000/example"
    assert result.paper.pmid == "123456"
    assert str(result.paper.pdf_url) == "https://example.org/paper.pdf"
    assert "crossref" in result.sources_checked
    assert "unpaywall" in result.sources_checked
