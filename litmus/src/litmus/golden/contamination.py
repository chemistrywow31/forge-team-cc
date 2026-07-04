"""golden/contamination.py — Contamination screening for golden items (R10).

Screen every new golden item for contamination (embedding cosine similarity +
memorization-probe recall) before admission.  Matches are flagged and refused;
clean items are admitted.

Design seam: Embedder and MemorizationProbe are Protocols — injected by the
caller, never instantiated here.  No live network calls originate from this
module (stack-python: no real network outside tmp_path; spec §"Risks &
mitigations" contamination; design.md §"Alternatives rejected" no vector DB).

Source: spec-delta.md §R10; design.md §"Data model" (embedding column).
Milestone: M3-T03 (m3-contamination.md).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

# Default cosine-similarity threshold above which an item is flagged near-dup.
_DEFAULT_THRESHOLD: float = 0.85


class Embedder(Protocol):
    """Pluggable embedding provider seam (injected; no live calls here)."""

    def embed(self, text: str) -> list[float]:
        """Return a dense vector representation for *text*."""
        ...


class MemorizationProbe(Protocol):
    """Pluggable memorization probe seam (injected)."""

    def is_recalled(self, item_text: str) -> bool:
        """Return True iff the model recalls *item_text* verbatim."""
        ...


@dataclass
class ContaminationResult:
    """Outcome of a contamination screening operation (R10).

    Attributes:
        admitted:       True iff the item passed all checks and is accepted.
        similarity:     Max cosine similarity to any existing item; None when
                        *existing* is empty (embedding check skipped).
        matched_item_id: Index within *existing* of the closest item; None when
                        no near-duplicate was found.
        memorized:      True iff the memorization probe flagged the item.
    """

    admitted: bool
    similarity: float | None = None
    matched_item_id: int | None = None
    memorized: bool = False


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity in [-1, 1]; returns 0.0 for any zero vector."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def screen(
    *,
    item: str,
    existing: list[str],
    embedder: Embedder,
    probe: MemorizationProbe,
    threshold: float = _DEFAULT_THRESHOLD,
) -> ContaminationResult:
    """Screen a candidate golden item for contamination (R10).

    Two independent checks run in sequence:

    1. Embedding similarity: compute cosine similarity between *item*'s
       embedding and each item in *existing*.  Flag if the maximum similarity
       is at or above *threshold* (default 0.85).
    2. Memorization probe: flag if *probe* reports that the model recalls
       *item* verbatim.

    An item that triggers either check is NOT admitted (``admitted=False``).
    A clean item — below the similarity threshold and not recalled — is
    admitted (``admitted=True``).

    Args:
        item:      Text of the candidate item to screen.
        existing:  Texts of existing baseline items to compare against.
        embedder:  Injected Embedder (no live network calls here).
        probe:     Injected MemorizationProbe.
        threshold: Cosine-similarity threshold for near-duplicate detection.

    Returns:
        ContaminationResult describing the screening outcome.
    """
    # --- embedding similarity check ------------------------------------------
    max_similarity: float | None = None
    matched_idx: int | None = None

    if existing:
        item_vec = embedder.embed(item)
        for idx, existing_text in enumerate(existing):
            existing_vec = embedder.embed(existing_text)
            sim = _cosine_similarity(item_vec, existing_vec)
            if max_similarity is None or sim > max_similarity:
                max_similarity = sim
                matched_idx = idx

    near_dup = max_similarity is not None and max_similarity >= threshold

    # --- memorization probe check --------------------------------------------
    memorized = probe.is_recalled(item)

    # --- admission gate ------------------------------------------------------
    admitted = not near_dup and not memorized

    return ContaminationResult(
        admitted=admitted,
        similarity=max_similarity,
        matched_item_id=matched_idx if near_dup else None,
        memorized=memorized,
    )
