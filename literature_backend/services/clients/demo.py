from __future__ import annotations

import hashlib

from literature_backend.schemas.paper import Author, Paper
from literature_backend.schemas.search import ParsedQuery
from literature_backend.services.clients.base import LiteratureClient


class DemoClient(LiteratureClient):
    """Deterministic local source for demos and tests.

    This source is disabled by default and labels results as demo data to avoid
    confusing generated examples with real scholarly records.
    """

    source_name = "demo"

    async def search(self, query: ParsedQuery, limit: int) -> list[Paper]:
        title = f"Demo result for {query.topic}"
        return [
            Paper(
                id=f"paper_{hashlib.sha1(title.encode('utf-8')).hexdigest()[:16]}",
                title=title,
                authors=[Author(name="Demo Author")],
                year=query.year_to or query.year_from,
                venue="Demo Source",
                abstract=(
                    "This is deterministic demo data. Enable real sources for actual "
                    "scholarly records."
                ),
                url="https://example.org/demo-paper",
                citation_count=0,
                source=self.source_name,
                is_open_access=False,
            )
        ][:limit]

