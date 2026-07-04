"""Provider Adapter contract: Protocol + NormalizedResult dataclass.

All adapters return a NormalizedResult with the 5 fields:
    text, tokens_in, tokens_out, cost, latency_ms

The ProviderAdapter Protocol defines the complete() interface so the
runner can call any adapter interchangeably (BC2/BC8).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol


@dataclass
class NormalizedResult:
    """Canonical normalized shape returned by every provider adapter."""

    text: str
    tokens_in: int
    tokens_out: int
    cost: Decimal
    latency_ms: float


class ProviderAdapter(Protocol):
    """Structural protocol for all provider adapters.

    Implementors: AnthropicAdapter, OpenAICompatAdapter.
    The runner calls complete() for each item; adapters normalize the
    provider-specific response shape to NormalizedResult.
    """

    def complete(self, prompt: str, params: dict[str, Any]) -> NormalizedResult:
        """Send *prompt* to the provider and return a NormalizedResult.

        Args:
            prompt: The text prompt to evaluate.
            params: Provider-specific params (e.g. temperature, max_tokens).

        Returns:
            NormalizedResult with all 5 fields populated.
        """
        ...
