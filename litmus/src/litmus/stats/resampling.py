"""K-resampling and per-slice verdict engine.

R14: per-slice verdict is the gate; aggregate is navigation-only
     (decisional=False).  K=3 is the default resampling count.

Public API
----------
resample(items, k=3) -> list[list]
    Return k bootstrap resampled sets from items.  Raises ValueError for k<=0.

slice_verdicts(results) -> dict[str, bool]
    Return one pass/fail verdict per named slice.

aggregate(results) -> AggregateResult
    Navigation-only aggregate; .decisional is always False.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


def resample(items: list, k: int = 3) -> list[list]:
    """Return k resampled (bootstrap) sets from items.

    Parameters
    ----------
    items:
        Evaluation items to resample from.
    k:
        Number of resampled sets to produce (default 3 per R14).
        Must be a positive integer.

    Returns
    -------
    list[list]
        A list of exactly k resampled sets, each the same length as items.

    Raises
    ------
    ValueError
        When k <= 0.
    """
    if k <= 0:
        raise ValueError(f"k must be a positive integer; got k={k!r}")

    rng = random.Random()
    n = len(items)
    return [[rng.choice(items) for _ in range(n)] for _ in range(k)]


def slice_verdicts(results: dict[str, list[float]], threshold: float = 0.80) -> dict[str, bool]:
    """Compute a pass/fail verdict for each named slice.

    The verdict for a slice is True when its mean score exceeds threshold.
    This is the gate-bearing signal; aggregate() must NOT be used as a gate.

    Parameters
    ----------
    results:
        Mapping of slice name → list of scores.
    threshold:
        Pass threshold (default 0.80).  A slice passes when mean >= threshold.

    Returns
    -------
    dict[str, bool]
        One verdict (True = pass, False = fail) per slice name.
    """
    return {
        name: (sum(scores) / len(scores)) >= threshold
        for name, scores in results.items()
    }


@dataclass(frozen=True)
class AggregateResult:
    """Navigation-only aggregate across all slices.

    Attributes
    ----------
    mean:
        Mean score across all slices (for display / navigation only).
    decisional:
        Always False — the aggregate is never the gate input (R14).
    """

    mean: float
    decisional: bool = False


def aggregate(results: dict[str, list[float]]) -> AggregateResult:
    """Produce a navigation-only aggregate across all named slices.

    The returned object carries decisional=False; callers MUST use
    slice_verdicts() for any gate decision.

    Parameters
    ----------
    results:
        Mapping of slice name → list of scores.

    Returns
    -------
    AggregateResult
        mean across all slices, decisional=False.
    """
    all_scores: list[float] = [s for scores in results.values() for s in scores]
    overall_mean = sum(all_scores) / len(all_scores) if all_scores else 0.0
    return AggregateResult(mean=overall_mean, decisional=False)
