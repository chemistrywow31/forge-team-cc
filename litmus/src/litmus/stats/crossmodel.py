"""Cross-model quality/cost/latency table with paired-difference conclusion.

R18 (§1.2 F7, §5.1 rule 8, DoD 3): one table with quality/cost/latency columns
per candidate model; a paired Δ+CI+significance verdict accompanies the table.
R19 (§5.4): cross-fingerprint comparisons are refused with CrossFingerprintError.

Public API
----------
cross_model_table(standard_fingerprint, runs) -> CrossModelTable
    Aggregate per-model quality/cost/latency and compute paired verdict.

CrossFingerprintError
    Raised when any run's standard_fingerprint does not match the target.

ModelRun
    Input: per-item paired results for one candidate model.

CrossModelRow
    One row in the output table (model_fingerprint + quality/cost/latency).

CrossModelTable
    Output: rows + paired_verdict (PairedResult from stats.paired).
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from decimal import Decimal

from litmus.stats.paired import PairedResult, paired_diff


class CrossFingerprintError(Exception):
    """Raised when runs from different standard fingerprints are mixed.

    Cross-fingerprint comparison is refused by R19 §5.4.
    All ModelRun inputs must share the same standard_fingerprint as the
    standard_fingerprint argument passed to cross_model_table().
    """


@dataclass(frozen=True)
class ModelRun:
    """Per-item evaluation results for one candidate model.

    Attributes
    ----------
    model_fingerprint:
        Unique fingerprint identifying the candidate model configuration.
    standard_fingerprint:
        Fingerprint of the StandardVersion evaluated against.  Must match
        the standard_fingerprint argument of cross_model_table().
    quality_scores:
        Paired per-item quality scores (0.0–1.0 typically).  One score
        per evaluation item, in the same order across all ModelRun inputs.
    costs:
        Per-item token cost (Decimal for precision).
    latencies:
        Per-item latency in seconds (Decimal for precision).
    """

    model_fingerprint: str
    standard_fingerprint: str
    quality_scores: list[float]
    costs: list[Decimal]
    latencies: list[Decimal]


@dataclass(frozen=True)
class CrossModelRow:
    """One row in the cross-model comparison table.

    Attributes
    ----------
    model_fingerprint:
        Identifies the candidate model.
    quality:
        Mean quality score across all evaluation items.
    cost:
        Mean per-item cost.
    latency:
        Mean per-item latency.
    """

    model_fingerprint: str
    quality: float
    cost: Decimal
    latency: Decimal


@dataclass(frozen=True)
class CrossModelTable:
    """Cross-model comparison table with paired-difference conclusion.

    Attributes
    ----------
    rows:
        One CrossModelRow per candidate model (quality/cost/latency aggregates).
    paired_verdict:
        Paired Δ+CI+significance comparing the first two models on quality
        scores.  None when fewer than two models are provided.
    """

    rows: list[CrossModelRow]
    paired_verdict: PairedResult | None


def cross_model_table(
    standard_fingerprint: str,
    runs: list[ModelRun],
    alpha: float = 0.05,
) -> CrossModelTable:
    """Build a cross-model quality/cost/latency table with paired verdict.

    Parameters
    ----------
    standard_fingerprint:
        The standard fingerprint that every run must share.
    runs:
        Per-model evaluation results.  All must share standard_fingerprint.
    alpha:
        Significance level for the paired t-test (default 0.05).

    Returns
    -------
    CrossModelTable
        rows: one row per model with quality/cost/latency means.
        paired_verdict: Δ+CI+significance from stats.paired.paired_diff
        comparing runs[0] (a) vs runs[1] (b) on quality_scores.
        None when len(runs) < 2.

    Raises
    ------
    CrossFingerprintError
        When any run's standard_fingerprint differs from standard_fingerprint
        (R19 §5.4 cross-fingerprint refusal).
    """
    for run in runs:
        if run.standard_fingerprint != standard_fingerprint:
            raise CrossFingerprintError(
                f"Run for model {run.model_fingerprint!r} uses standard_fingerprint "
                f"{run.standard_fingerprint!r}; expected {standard_fingerprint!r}. "
                f"Cross-fingerprint comparison refused (R19 §5.4)."
            )

    rows: list[CrossModelRow] = [
        CrossModelRow(
            model_fingerprint=run.model_fingerprint,
            quality=statistics.mean(run.quality_scores),
            cost=sum(run.costs, Decimal("0")) / len(run.costs),
            latency=sum(run.latencies, Decimal("0")) / len(run.latencies),
        )
        for run in runs
    ]

    paired_verdict: PairedResult | None = None
    if len(runs) >= 2:
        # Paired difference: runs[0] as baseline (a), runs[1] as candidate (b).
        # Quality scores must be paired (same items, same order).
        paired_verdict = paired_diff(
            a=runs[0].quality_scores,
            b=runs[1].quality_scores,
            alpha=alpha,
        )

    return CrossModelTable(rows=rows, paired_verdict=paired_verdict)
