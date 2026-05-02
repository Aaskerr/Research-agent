from __future__ import annotations

import hashlib

import httpx

from literature_backend.schemas.paper import Author, Paper


class ZoteroClient:
    base_url = "https://api.zotero.org"

    def __init__(self, timeout_seconds: float = 15, api_key: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key

    def fetch_items(
        self,
        library_type: str,
        library_id: str,
        limit: int = 50,
        collection_key: str | None = None,
        api_key: str | None = None,
    ) -> list[Paper]:
        headers = {}
        effective_key = api_key or self.api_key
        if effective_key:
            headers["Zotero-API-Key"] = effective_key

        if collection_key:
            path = f"/{library_type}/{library_id}/collections/{collection_key}/items/top"
        else:
            path = f"/{library_type}/{library_id}/items/top"
        params = {"limit": min(limit, 100), "format": "json"}
        with httpx.Client(timeout=self.timeout_seconds, headers=headers) as client:
            response = client.get(f"{self.base_url}{path}", params=params)
            response.raise_for_status()
            items = response.json()
        return [self._parse_item(item) for item in items if item.get("data", {}).get("title")]

    def _parse_item(self, item: dict) -> Paper:
        data = item.get("data", {})
        creators = [
            Author(
                name=" ".join(
                    filter(None, [creator.get("firstName"), creator.get("lastName")])
                )
                or creator.get("name", "Unknown")
            )
            for creator in data.get("creators", [])
            if creator.get("firstName") or creator.get("lastName") or creator.get("name")
        ]
        doi = (data.get("DOI") or "").strip().lower() or None
        url = data.get("url")
        date = str(data.get("date") or "")
        year = int(date[:4]) if date[:4].isdigit() else None
        key = item.get("key") or doi or data.get("title", "")
        return Paper(
            id=f"paper_{_stable_id('zotero', key)}",
            title=data.get("title") or "Untitled",
            authors=creators,
            year=year,
            venue=data.get("publicationTitle"),
            abstract=data.get("abstractNote"),
            doi=doi,
            url=url,
            source="zotero",
            source_ids={"zotero": item.get("key", "")},
            keywords=[tag.get("tag", "") for tag in data.get("tags", []) if tag.get("tag")],
        )


def _stable_id(*parts: str) -> str:
    joined = "::".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
