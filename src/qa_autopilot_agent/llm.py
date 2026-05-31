"""Minimal DeepSeek/OpenAI-compatible client used for optional planning."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, cast
from urllib.error import HTTPError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class LLMConfig:
    api_key: str
    model: str = "deepseek-v4-flash"
    base_url: str = "https://api.deepseek.com"
    timeout_seconds: int = 45

    @staticmethod
    def from_env() -> LLMConfig | None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            return None
        return LLMConfig(
            api_key=api_key,
            model=os.getenv("QA_AGENT_MODEL", "deepseek-v4-flash"),
            base_url=os.getenv("QA_AGENT_BASE_URL", "https://api.deepseek.com"),
        )


class DeepSeekClient:
    """Small OpenAI-compatible chat-completions client.

    The core agent does not depend on this for deterministic operation; it is
    only used when users explicitly opt into LLM planning.
    """

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def complete_json(self, system: str, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        url = f"{self.config.base_url.rstrip('/')}/chat/completions"
        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.config.timeout_seconds) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"DeepSeek request failed: HTTP {exc.code}: {body}") from exc
        content = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise RuntimeError("DeepSeek response did not contain a JSON object")
        return cast(dict[str, Any], parsed)
