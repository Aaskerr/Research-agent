from __future__ import annotations

import httpx


class UnpaywallClient:
    base_url = "https://api.unpaywall.org/v2"

    def __init__(self, email: str | None, timeout_seconds: float = 15) -> None:
        self.email = email
        self.timeout_seconds = timeout_seconds

    @property
    def enabled(self) -> bool:
        return bool(self.email)

    def lookup(self, doi: str) -> dict | None:
        if not self.enabled:
            return None
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(
                f"{self.base_url}/{doi}",
                params={"email": self.email},
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
