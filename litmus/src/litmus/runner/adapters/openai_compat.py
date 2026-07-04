"""OpenAI-compatible provider adapter — normalizes OpenAI SDK responses to NormalizedResult.

Covers any endpoint that speaks the OpenAI chat-completions API (OpenAI, Azure OpenAI,
local models via ollama/vLLM, etc.).  The SDK client and model are injected so tests can
mock without network calls.
"""

from __future__ import annotations

import time
from decimal import Decimal
from typing import Any

from litmus.runner.adapters.base import NormalizedResult


class OpenAICompatAdapter:
    """Adapter for OpenAI-compatible chat-completions endpoints."""

    def __init__(self, client: Any = None, model: str = "gpt-4o") -> None:
        """Create the adapter.

        Args:
            client: An OpenAI SDK client (or compatible stub). When None, the
                real ``openai.OpenAI()`` client is constructed lazily.
            model: The model identifier forwarded to the completions endpoint.
        """
        if client is None:
            import openai  # lazy — SDK optional in test environments

            client = openai.OpenAI()
        self._client = client
        self._model = model

    def complete(self, prompt: str, params: dict[str, Any]) -> NormalizedResult:
        """Call the OpenAI-compatible chat-completions endpoint and return a NormalizedResult.

        Args:
            prompt: The prompt text sent as the user message.
            params: Optional overrides forwarded as kwargs (excluding ``model``).

        Returns:
            NormalizedResult with provider response fields populated.
        """
        extra = {k: v for k, v in params.items() if k != "model"}

        t0 = time.monotonic()
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            **extra,
        )
        latency_ms = (time.monotonic() - t0) * 1000

        text: str = response.choices[0].message.content
        tokens_in: int = response.usage.prompt_tokens
        tokens_out: int = response.usage.completion_tokens
        # Cost requires an external price schedule; default to zero.
        cost = Decimal("0")

        return NormalizedResult(
            text=text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost=cost,
            latency_ms=latency_ms,
        )
