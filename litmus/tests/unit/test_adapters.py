"""RED unit tests for the Provider Adapter contract — M2-T03r.

Asserts that AnthropicAdapter and OpenAICompatAdapter both normalize their
provider responses to the same NormalizedResult shape:
    {text, tokens_in, tokens_out, cost, latency_ms}

These tests FAIL until M2-T03 implements:
    src/litmus/runner/adapters/base.py
    src/litmus/runner/adapters/anthropic.py
    src/litmus/runner/adapters/openai_compat.py

Correct failure reason (RED state):
    ModuleNotFoundError: No module named 'litmus.runner'

M2 infra guard (no owned R); no test-cases.md row is added per plan/m2-runner-adapters.md.
Milestone: M2 (plan/m2-runner-adapters.md task M2-T03r step 1).
"""

from __future__ import annotations

from types import SimpleNamespace

from litmus.runner.adapters.anthropic import AnthropicAdapter  # RED: no module
from litmus.runner.adapters.base import NormalizedResult  # RED: no module
from litmus.runner.adapters.openai_compat import OpenAICompatAdapter  # RED: no module

# ---------------------------------------------------------------------------
# Expected normalized shape — the contract between adapters and runner.py
# ---------------------------------------------------------------------------

_EXPECTED_FIELDS: frozenset[str] = frozenset(
    {"text", "tokens_in", "tokens_out", "cost", "latency_ms"}
)

# ---------------------------------------------------------------------------
# Fake provider clients — injected into adapters so no real network calls fire
# ---------------------------------------------------------------------------


class _FakeAnthropicMessages:
    """Stubs the `client.messages` namespace of the Anthropic SDK."""

    def create(self, **kwargs: object) -> object:
        return SimpleNamespace(
            content=[SimpleNamespace(text="stubbed anthropic response text")],
            usage=SimpleNamespace(input_tokens=12, output_tokens=6),
        )


class _FakeAnthropicClient:
    """Drop-in replacement for `anthropic.Anthropic()` — injected into AnthropicAdapter."""

    messages = _FakeAnthropicMessages()


class _FakeOpenAIChatCompletions:
    """Stubs the `client.chat.completions` namespace of the OpenAI SDK."""

    def create(self, **kwargs: object) -> object:
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content="stubbed openai response text"))
            ],
            usage=SimpleNamespace(prompt_tokens=8, completion_tokens=4),
        )


class _FakeOpenAIClient:
    """Drop-in replacement for `openai.OpenAI()` — injected into OpenAICompatAdapter."""

    chat = SimpleNamespace(completions=_FakeOpenAIChatCompletions())


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------

_PROMPT = "Evaluate this model response step by step."
_PARAMS: dict[str, object] = {"temperature": 0.0, "max_tokens": 256}


# ---------------------------------------------------------------------------
# Test 1 — Anthropic adapter normalizes to NormalizedResult
# ---------------------------------------------------------------------------


def test_anthropic_adapter_normalizes_to_standard_shape() -> None:
    """Given a stubbed Anthropic client response,
    When AnthropicAdapter.complete() is called,
    Then a NormalizedResult is returned with all 5 fields non-negative.

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 1.
    Requirement link: none (infra guard).
    """
    adapter = AnthropicAdapter(client=_FakeAnthropicClient())
    result = adapter.complete(prompt=_PROMPT, params=_PARAMS)

    assert isinstance(result, NormalizedResult), (
        f"AnthropicAdapter.complete() must return NormalizedResult, got {type(result)}"
    )
    assert result.text, "text must be a non-empty string"
    assert result.tokens_in >= 0, f"tokens_in must be >= 0, got {result.tokens_in}"
    assert result.tokens_out >= 0, f"tokens_out must be >= 0, got {result.tokens_out}"
    assert result.cost >= 0, f"cost must be >= 0, got {result.cost}"
    assert result.latency_ms >= 0, f"latency_ms must be >= 0, got {result.latency_ms}"


# ---------------------------------------------------------------------------
# Test 2 — OpenAI-compat adapter normalizes to NormalizedResult
# ---------------------------------------------------------------------------


def test_openai_compat_adapter_normalizes_to_standard_shape() -> None:
    """Given a stubbed OpenAI-compatible client response,
    When OpenAICompatAdapter.complete() is called,
    Then a NormalizedResult is returned with all 5 fields non-negative.

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 1.
    Requirement link: none (infra guard).
    """
    adapter = OpenAICompatAdapter(client=_FakeOpenAIClient(), model="gpt-4o")
    result = adapter.complete(prompt=_PROMPT, params=_PARAMS)

    assert isinstance(result, NormalizedResult), (
        f"OpenAICompatAdapter.complete() must return NormalizedResult, got {type(result)}"
    )
    assert result.text, "text must be a non-empty string"
    assert result.tokens_in >= 0, f"tokens_in must be >= 0, got {result.tokens_in}"
    assert result.tokens_out >= 0, f"tokens_out must be >= 0, got {result.tokens_out}"
    assert result.cost >= 0, f"cost must be >= 0, got {result.cost}"
    assert result.latency_ms >= 0, f"latency_ms must be >= 0, got {result.latency_ms}"


# ---------------------------------------------------------------------------
# Test 3 — Both adapters expose exactly the same 5-field normalized shape
# ---------------------------------------------------------------------------


def test_both_adapters_produce_identical_field_set() -> None:
    """Given both adapters complete successfully with stubbed clients,
    When the returned NormalizedResult objects are inspected,
    Then both expose exactly the fields {text, tokens_in, tokens_out, cost, latency_ms}
    — no extra or missing fields (this is the cross-adapter contract).

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 1.
    """
    anthropic_result = AnthropicAdapter(client=_FakeAnthropicClient()).complete(
        prompt=_PROMPT, params=_PARAMS
    )
    openai_result = OpenAICompatAdapter(client=_FakeOpenAIClient(), model="gpt-4o").complete(
        prompt=_PROMPT, params=_PARAMS
    )

    # NormalizedResult is declared as a dataclass in adapters/base.py
    for label, result in [("AnthropicAdapter", anthropic_result), ("OpenAICompatAdapter", openai_result)]:
        actual = frozenset(result.__dataclass_fields__.keys())  # type: ignore[attr-defined]
        assert actual == _EXPECTED_FIELDS, (
            f"{label} NormalizedResult fields {actual!r} != expected {_EXPECTED_FIELDS!r}"
        )
