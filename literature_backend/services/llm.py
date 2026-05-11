from __future__ import annotations

import json

import httpx


class StructuredLLMClient:
    def __init__(
        self,
        base_url: str | None,
        api_key: str | None,
        model: str | None,
        timeout_seconds: float = 45,
    ) -> None:
        self.base_url = base_url.rstrip("/") if base_url else None
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.model)

    def complete_json_schema(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
    ) -> dict:
        if not self.enabled:
            raise RuntimeError("LLM structured output is not configured")

        headers = {"content-type": "application/json; charset=utf-8"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "paper_summary",
                    "strict": True,
                    "schema": schema,
                },
            },
        }

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        message = data["choices"][0]["message"]
        content = message.get("content", "")
        if isinstance(content, list):
            text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        else:
            text = str(content)
        return json.loads(text)

    def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """Generate raw text output (no JSON schema)."""
        if not self.enabled:
            raise RuntimeError("LLM structured output is not configured")

        headers = {"content-type": "application/json; charset=utf-8"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return data["choices"][0]["message"]["content"]
