"""Anthropic provider adapter — normalizes Anthropic SDK responses to NormalizedResult.

The SDK client is injected via __init__ so tests can mock it without network calls.
When client=None (production), the real anthropic.Anthropic() client is created lazily
so import-time failures do not occur when the SDK is absent from the test environment.
"""

from __future__ import annotations

import time
from decimal import Decimal
from typing import Any

from litmus.runner.adapters.base import NormalizedResult


class AnthropicAdapter:
    """Adapter that calls the Anthropic messages API and normalizes the response."""

    def __init__(self, client: Any = None) -> None:
        """Create the adapter.

        Args:
            client: An Anthropic SDK client (or compatible stub). When None,
                the real ``anthropic.Anthropic()`` client is constructed lazily
                so tests that inject a fake client never import the SDK.
        """
        if client is None:
            import anthropic  # lazy — SDK optional in test environments

            client = anthropic.Anthropic()
        self._client = client

    def complete(self, prompt: str, params: dict[str, Any]) -> NormalizedResult:
        """Call the Anthropic messages endpoint and return a NormalizedResult.

        Args:
            prompt: The prompt text sent as the user message.
            params: Optional overrides; recognises ``model`` and ``max_tokens``.

        Returns:
            NormalizedResult with provider response fields populated.
        """
        model = str(params.get("model", "claude-3-opus-20240229"))
        max_tokens = int(params.get("max_tokens", 1024))

        t0 = time.monotonic()
        response = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        latency_ms = (time.monotonic() - t0) * 1000

        text: str = response.content[0].text
        tokens_in: int = response.usage.input_tokens
        tokens_out: int = response.usage.output_tokens
        # Cost requires an external price schedule; default to zero.
        cost = Decimal("0")

        return NormalizedResult(
            text=text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost=cost,
            latency_ms=latency_ms,
        )
