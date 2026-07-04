"""R18 RED tests: cross-model quality/cost/latency table with paired-difference verdict.

M4-T10r: RED tests only; production code lives in stats/crossmodel.py (M4-T10).

TC-M4-18 covers:
  (a) one table with quality, cost, latency columns for each candidate model
  (b) paired-Δ + CI + significance verdict accompanies the table (§8.4 CI rules)
  (c) cross-fingerprint rows are refused (R19 §5.4)
TC-031 end-to-end combined scenario (model swap → one table + paired verdict).

RED state: collection fails with
    ModuleNotFoundError: No module named 'litmus.stats.crossmodel'
(M4-T10 creates src/litmus/stats/crossmodel.py and web/templates/crossmodel_table.html;
this file is the RED harness.)

Requirements: R18 (§1.2 F7, §5.1 rule 8, DoD 3); R19 (cross-fingerprint refusal §5.4).
Source: spec-delta.md §R18 §R19; plan m4e-report-crossmodel.md M4-T10r.
Milestone: M4e.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T10 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.stats.crossmodel'
# ---------------------------------------------------------------------------
from litmus.stats.crossmodel import (  # RED anchor  # noqa: F401
    CrossFingerprintError,
    ModelRun,
    cross_model_table,
)

# ---------------------------------------------------------------------------
# Deterministic fixtures — no DB writes, no network, rollback-free.
# cross_model_table is a pure computation function; inputs are Python values.
# ---------------------------------------------------------------------------

_STANDARD_FP = "std-fp-2026-m4e-001"
_MODEL_A_FP = "target-fp-model-alpha"
_MODEL_B_FP = "target-fp-model-beta"

# 10 paired per-item results (fixed order); model B is consistently ~+0.10 above A
# so the paired difference is significant at alpha=0.05.
_A_QUALITY: list[float] = [0.60, 0.70, 0.80, 0.65, 0.75, 0.90, 0.55, 0.85, 0.70, 0.80]
_B_QUALITY: list[float] = [0.70, 0.75, 0.85, 0.70, 0.80, 0.95, 0.60, 0.90, 0.75, 0.85]

_A_COSTS: list[Decimal] = [Decimal("0.010")] * 10
_B_COSTS: list[Decimal] = [Decimal("0.008")] * 10

_A_LATENCIES: list[Decimal] = [Decimal("1.20")] * 10
_B_LATENCIES: list[Decimal] = [Decimal("0.90")] * 10


def _model_a() -> ModelRun:
    return ModelRun(
        model_fingerprint=_MODEL_A_FP,
        standard_fingerprint=_STANDARD_FP,
        quality_scores=_A_QUALITY,
        costs=_A_COSTS,
        latencies=_A_LATENCIES,
    )


def _model_b() -> ModelRun:
    return ModelRun(
        model_fingerprint=_MODEL_B_FP,
        standard_fingerprint=_STANDARD_FP,
        quality_scores=_B_QUALITY,
        costs=_B_COSTS,
        latencies=_B_LATENCIES,
    )


# ---------------------------------------------------------------------------
# TC-M4-18-a: one table contains quality, cost, latency columns per model (R18)
# ---------------------------------------------------------------------------


def test_cross_model_table_has_quality_cost_latency_columns() -> None:
    """R18 §5.1 rule 8: single table exposes quality, cost, latency for each candidate.

    Given a StandardVersion evaluated against two candidate models,
    When cross_model_table is called,
    Then the result contains one row per model and each row exposes quality, cost,
    and latency columns.

    TC-M4-18-a | R18 | M4-T10r.
    """
    result = cross_model_table(_STANDARD_FP, [_model_a(), _model_b()])

    model_fps = {row.model_fingerprint for row in result.rows}
    assert _MODEL_A_FP in model_fps, "model A must appear in the cross-model table"
    assert _MODEL_B_FP in model_fps, "model B must appear in the cross-model table"

    for row in result.rows:
        assert hasattr(row, "quality"), (
            f"{row.model_fingerprint!r}: missing 'quality' column (R18 three-column table)"
        )
        assert hasattr(row, "cost"), (
            f"{row.model_fingerprint!r}: missing 'cost' column (R18 three-column table)"
        )
        assert hasattr(row, "latency"), (
            f"{row.model_fingerprint!r}: missing 'latency' column (R18 three-column table)"
        )


# ---------------------------------------------------------------------------
# TC-M4-18-b: paired Δ+CI+significance accompanies the table (R18, §8.4)
# ---------------------------------------------------------------------------


def test_cross_model_table_paired_verdict_accompanies_table() -> None:
    """R18 §8.4: a paired-difference verdict (Δ + CI + significance) accompanies the table.

    Given two candidate models evaluated against the same standard,
    When cross_model_table is called,
    Then result.paired_verdict carries delta, ci (lower < upper), and significance stamp.
    No two bare CI columns without a paired Δ are the comparison (§5.2 forbidden pattern).

    TC-M4-18-b | R18 | M4-T10r.
    """
    result = cross_model_table(_STANDARD_FP, [_model_a(), _model_b()])

    verdict = result.paired_verdict
    assert verdict is not None, (
        "cross_model_table must carry a paired_verdict alongside the table (R18 paired conclusion)"
    )
    assert hasattr(verdict, "delta"), (
        "paired_verdict must expose 'delta' (Δ; R18 paired-difference conclusion)"
    )
    assert hasattr(verdict, "ci"), (
        "paired_verdict must expose 'ci' tuple (CI; §8.4 CI rules)"
    )
    assert hasattr(verdict, "significant"), (
        "paired_verdict must expose 'significant' stamp (§8.4 significance stamp)"
    )
    ci_lower, ci_upper = verdict.ci
    assert ci_lower < ci_upper, (
        f"CI lower ({ci_lower}) must be strictly less than CI upper ({ci_upper})"
    )


# ---------------------------------------------------------------------------
# TC-M4-18-c: cross-fingerprint rows are refused (R19, §5.4)
# ---------------------------------------------------------------------------


def test_cross_fingerprint_rows_refuse_comparison() -> None:
    """R19 §5.4: runs from different standard fingerprints must raise CrossFingerprintError.

    Given one run against standard fp 'std-fp-2026-m4e-001' and one run against
    a different standard fp 'std-fp-DIFFERENT-999',
    When cross_model_table is called with the first standard fp,
    Then CrossFingerprintError is raised (cross-fingerprint comparison refused).

    TC-M4-18-c | R19 | M4-T10r.
    """
    run_correct_std = _model_a()  # standard_fingerprint = _STANDARD_FP
    run_wrong_std = ModelRun(
        model_fingerprint=_MODEL_B_FP,
        standard_fingerprint="std-fp-DIFFERENT-999",  # cross-fingerprint mismatch
        quality_scores=_B_QUALITY,
        costs=_B_COSTS,
        latencies=_B_LATENCIES,
    )
    with pytest.raises(CrossFingerprintError):
        cross_model_table(_STANDARD_FP, [run_correct_std, run_wrong_std])


# ---------------------------------------------------------------------------
# TC-031: end-to-end R18 scenario (model swap → one table + paired verdict)
# ---------------------------------------------------------------------------


def test_cross_model_report_contains_quality_cost_latency_and_paired_verdict() -> None:
    """R18 full scenario: model swap evaluated against a standard yields one table + verdict.

    Given a model swap (two candidates) evaluated against a standard version,
    When the cross-model report is rendered,
    Then quality, cost, and latency appear in one table with a paired-difference verdict.

    TC-031 | R18 | spec-delta §R18 'quality/cost/latency appear in one table with
    a paired difference verdict' | M4-T10r.
    """
    result = cross_model_table(_STANDARD_FP, [_model_a(), _model_b()])

    # One table with exactly two model rows
    assert len(result.rows) == 2, (
        f"cross_model_table must produce exactly 2 rows for 2 candidates; got {len(result.rows)}"
    )
    for row in result.rows:
        assert hasattr(row, "quality"), "table row missing 'quality' (R18)"
        assert hasattr(row, "cost"), "table row missing 'cost' (R18)"
        assert hasattr(row, "latency"), "table row missing 'latency' (R18)"

    # Paired verdict alongside the table
    assert result.paired_verdict is not None, (
        "paired_verdict must accompany the table (R18 'paired difference conclusion')"
    )
    assert hasattr(result.paired_verdict, "delta"), "paired_verdict missing 'delta'"
    assert hasattr(result.paired_verdict, "ci"), "paired_verdict missing 'ci'"
    assert hasattr(result.paired_verdict, "significant"), "paired_verdict missing 'significant'"
