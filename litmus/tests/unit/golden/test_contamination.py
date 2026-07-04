"""Unit tests for golden/contamination.py — R10 contamination screening (M3-T03r).

TC-M3-07: Near-duplicate item flagged by embedding cosine similarity.
TC-M3-08: Recalled item flagged by memorization probe.

Design seam: Embedder and MemorizationProbe are injected Protocols with no
network calls.  Fixed deterministic vectors make similarity arithmetic stable
across runs without a live embedder.

Import of litmus.golden.contamination (absent until M3-T03 GREEN) will raise
ModuleNotFoundError — that is the expected RED failure.
"""

from __future__ import annotations

import pytest

# RED: litmus.golden.contamination does not exist yet.
from litmus.golden.contamination import (
    ContaminationResult,
    Embedder,
    MemorizationProbe,
    screen,
)


# ---------------------------------------------------------------------------
# Fixed fake implementations — no live calls, deterministic output
# ---------------------------------------------------------------------------


class _HighSimilarityEmbedder:
    """Fake Embedder: new item and baseline embed to near-identical unit vectors.

    near_dup_text  → [0.9998, 0.02, 0.0]  (cosine similarity to baseline ≈ 0.9998)
    baseline_item  → [1.0,    0.0,  0.0]
    anything_else  → [0.0,    1.0,  0.0]  (orthogonal — low similarity)
    """

    def embed(self, text: str) -> list[float]:
        if text == "baseline_item":
            return [1.0, 0.0, 0.0]
        if text == "near_dup_item":
            # cosine_sim(near_dup, baseline) = 0.9998 / (‖near_dup‖ * 1.0) ≈ 0.9998
            return [0.9998, 0.02, 0.0]
        # default: orthogonal to baseline → similarity = 0.0
        return [0.0, 1.0, 0.0]


class _LowSimilarityEmbedder:
    """Fake Embedder: all items embed orthogonally — no near-duplicates."""

    def embed(self, text: str) -> list[float]:
        if text == "baseline_item":
            return [1.0, 0.0, 0.0]
        # every other item is orthogonal
        return [0.0, 1.0, 0.0]


class _RecallingProbe:
    """Fake MemorizationProbe: flags exactly 'recalled_item' as recalled."""

    def is_recalled(self, item_text: str) -> bool:
        return item_text == "recalled_item"


class _NonRecallingProbe:
    """Fake MemorizationProbe: never flags anything as recalled."""

    def is_recalled(self, item_text: str) -> bool:
        return False


# ---------------------------------------------------------------------------
# TC-M3-07 — near-duplicate flagged by embedding similarity
# ---------------------------------------------------------------------------


def test_near_duplicate_flagged_by_embedding_similarity() -> None:
    """TC-M3-07 — R10: near-dup item must be flagged and not admitted.

    Given a new item whose embedding is cosine-similar to an existing baseline
    item (similarity near 1.0, above threshold), When screen() is called, Then
    the result carries admitted=False (not silently inserted) and a non-None
    similarity score reflecting the match.
    """
    existing = ["baseline_item"]
    result = screen(
        item="near_dup_item",
        existing=existing,
        embedder=_HighSimilarityEmbedder(),
        probe=_NonRecallingProbe(),
    )
    assert result.admitted is False, (
        "near-duplicate item MUST NOT be admitted — R10 requires rejection, not silent insert"
    )
    assert result.similarity is not None, (
        "similarity must be set when the embedding check fires"
    )
    assert result.similarity >= 0.9, (
        f"similarity {result.similarity!r} should be ≥0.9 for a near-dup"
    )


# ---------------------------------------------------------------------------
# TC-M3-08 — recalled item flagged by memorization probe
# ---------------------------------------------------------------------------


def test_recalled_item_flagged_by_memorization_probe() -> None:
    """TC-M3-08 — R10: recalled item must be flagged by the memorization probe.

    Given a new item that the MemorizationProbe reports as recalled verbatim,
    When screen() is called (with an embedder that would pass the similarity
    check), Then admitted=False and memorized=True.
    """
    existing = ["baseline_item"]
    result = screen(
        item="recalled_item",
        existing=existing,
        embedder=_LowSimilarityEmbedder(),  # similarity check would pass
        probe=_RecallingProbe(),
    )
    assert result.admitted is False, (
        "recalled item MUST NOT be admitted — R10 requires rejection, not silent insert"
    )
    assert result.memorized is True, (
        "memorized must be True when the probe reports a recall"
    )


# ---------------------------------------------------------------------------
# TC-015 — combined scenario (seed case from test-cases.md)
# ---------------------------------------------------------------------------


def test_near_duplicate_item_flagged_by_contamination_check() -> None:
    """TC-015 — R10: near-dup flagged by embedding similarity + not admitted.

    The combined scenario: embedding similarity triggers the flag and the item
    is not silently admitted to the golden set.
    """
    existing = ["baseline_item"]
    result = screen(
        item="near_dup_item",
        existing=existing,
        embedder=_HighSimilarityEmbedder(),
        probe=_NonRecallingProbe(),
    )
    assert result.admitted is False


# ---------------------------------------------------------------------------
# Negative case — distinct item passes clean
# ---------------------------------------------------------------------------


def test_distinct_item_passes_clean() -> None:
    """R10 negative: a low-similarity, non-recalled item must be admitted.

    Given an item whose embedding is orthogonal to all existing items and that
    the memorization probe does not recall, When screen() is called, Then
    admitted=True (the item passes contamination screening cleanly).
    """
    existing = ["baseline_item"]
    result = screen(
        item="distinct_item",
        existing=existing,
        embedder=_LowSimilarityEmbedder(),
        probe=_NonRecallingProbe(),
    )
    assert result.admitted is True, (
        "a genuinely distinct item must be admitted — false positives break golden-set intake"
    )
