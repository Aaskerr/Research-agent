from literature_backend.schemas.paper import Author, Paper
from literature_backend.services.dedup import PaperDeduplicator


def test_deduplicates_by_doi_and_keeps_best_metadata() -> None:
    papers = [
        Paper(
            id="paper_a",
            title="Example Paper",
            authors=[Author(name="Alice")],
            doi="10.1000/example",
            source="openalex",
            citation_count=2,
        ),
        Paper(
            id="paper_b",
            title="Example Paper",
            authors=[Author(name="Alice")],
            doi="10.1000/example",
            source="semantic_scholar",
            abstract="This paper studies retrieval augmented generation.",
            citation_count=10,
        ),
    ]

    result = PaperDeduplicator().deduplicate(papers)

    assert len(result) == 1
    assert result[0].citation_count == 10
    assert "openalex" in result[0].source
    assert "semantic_scholar" in result[0].source

