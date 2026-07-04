"""golden/provenance.py — Provenance enforcement for GoldenItem (R9, R7).

R9: Every GoldenItem MUST carry provenance ∈ {production, expert, synthetic};
    synthetic share MUST be capped (default ≤40%); the system MUST reject a set
    exceeding the cap.

R7 (ground_truth arm): ground truth MUST be human-authored; the writer is a
    human SME account, never an AI or service account.
"""

from __future__ import annotations


def enforce_synthetic_cap(
    *,
    current_synthetic: int,
    current_total: int,
    adding_provenance: str,
    cap: float = 0.40,
) -> None:
    """Raise ValueError if adding a synthetic item would exceed the cap (R9).

    Args:
        current_synthetic: Number of synthetic items currently in the set.
        current_total:     Total number of items currently in the set.
        adding_provenance: Provenance of the item being added.
        cap:               Maximum allowed synthetic fraction (default 0.40).

    Raises:
        ValueError: When adding_provenance is 'synthetic' and the resulting
                    share (current_synthetic + 1) / (current_total + 1) > cap.
    """
    if adding_provenance != "synthetic":
        return
    new_synthetic = current_synthetic + 1
    new_total = current_total + 1
    new_share = new_synthetic / new_total
    if new_share > cap:
        raise ValueError(
            f"Adding this synthetic item would push the synthetic share to "
            f"{new_synthetic}/{new_total} ({new_share:.1%}), "
            f"exceeding the ≤{cap:.0%} synthetic cap (R9)."
        )


def set_ground_truth(*, ground_truth: str, author_kind: str) -> None:
    """Guard: accept ground_truth only when author_kind is 'human_sme' (R7).

    Args:
        ground_truth: The ground truth text being set.
        author_kind:  The kind of account performing the write.

    Raises:
        ValueError: When author_kind is not 'human_sme' (AI/service accounts
                    are not permitted to set ground truth, R7).
    """
    if author_kind != "human_sme":
        raise ValueError(
            f"ground_truth writer must be a human SME account; "
            f"'{author_kind}' is not permitted — AI/service accounts are "
            f"rejected (R7)."
        )
