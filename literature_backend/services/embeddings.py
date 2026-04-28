from __future__ import annotations

import hashlib
import math

import httpx


class EmbeddingService:
    def __init__(
        self,
        provider: str = "deterministic",
        dimensions: int = 24,
        api_base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 30,
    ) -> None:
        self.provider = provider
        self.dimensions = dimensions
        self.api_base_url = api_base_url.rstrip("/") if api_base_url else None
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.provider == "openai_compatible" and self.api_base_url and self.model:
            return self._embed_remote(texts)
        return [self._embed_deterministic(text) for text in texts]

    def embed_text(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def _embed_remote(self, texts: list[str]) -> list[list[float]]:
        headers = {"content-type": "application/json; charset=utf-8"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.api_base_url}/embeddings",
                headers=headers,
                json={"model": self.model, "input": texts},
            )
            response.raise_for_status()
            payload = response.json()
        return [item["embedding"] for item in payload.get("data", [])]

    def _embed_deterministic(self, text: str) -> list[float]:
        values = [0.0] * self.dimensions
        tokens = [token for token in text.casefold().split() if token]
        if not tokens:
            return values
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for index in range(self.dimensions):
                values[index] += digest[index % len(digest)] / 255.0
        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0:
            return values
        return [value / norm for value in values]
