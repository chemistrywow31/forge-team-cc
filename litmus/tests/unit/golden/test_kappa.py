"""Unit tests for golden/kappa.py — R8 κ compute + gold-promotion guard (M3-T04r).

TC-M3-09 (block): Given a golden set labeled by 2 SMEs with κ=0.75,
When silver→gold promotion is attempted, Then it is blocked and the
refusal payload carries κ=0.75 vs threshold=0.8.

TC-M3-10 (batch-boundary-only): Given an open (not-closed) batch,
When κ computation is attempted, Then BatchNotClosedError is raised and
no κ value is produced.

Fixture design — deterministic, hand-computed, no randomness:
  16 items, 1 dimension "quality", annotators "A" and "B".

  Label sequence (0-indexed):
    items  0-6:  A=pass, B=pass  (7 pass-pass agreements)
    item   7:    A=pass, B=fail  (disagreement)
    item   8:    A=fail, B=pass  (disagreement)
    items  9-15: A=fail, B=fail  (7 fail-fail agreements)

  p_o  = (7 + 7) / 16 = 14/16 = 0.875
  Each annotator labels 8 items as pass and 8 as fail → p_e = (8/16)² + (8/16)² = 0.5
  κ    = (0.875 − 0.5) / (1 − 0.5) = 0.375 / 0.5 = 0.75  (exact)

Perfect-agreement fixture for the positive case (κ = 1.0 ≥ 0.8):
  items 0-2: A=pass, B=pass
  items 3-4: A=fail, B=fail
  p_o = 1.0 → κ = 1.0

Import of litmus.golden.kappa (absent until M3-T04 GREEN) raises
ModuleNotFoundError — that is the expected RED failure for this task.
"""

from __future__ import annotations

import pytest

# RED: litmus.golden.kappa does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.golden.kappa'
from litmus.golden.kappa import (
    Annotation,
    BatchAnnotations,
    BatchNotClosedError,
    KappaBelowThresholdError,
    KappaResult,
    compute_kappa,
    promote_to_gold,
)

# ---------------------------------------------------------------------------
# Fixture builders
# ---------------------------------------------------------------------------

DIMENSION = "quality"
ANNOTATOR_A = "annotator_A"
ANNOTATOR_B = "annotator_B"


def _build_kappa_075_batch(closed: bool) -> BatchAnnotations:
    """Return a BatchAnnotations object whose labels yield κ = 0.75 exactly.

    16 items, 1 dimension ("quality"), 2 annotators.

    Contingency table (P=pass, F=fail):
        B→  P   F
    A P [  7   1 ]   (row sum 8)
    A F [  1   7 ]   (row sum 8)
           ↑   ↑
          8   8  (col sums)

    p_o = (7+7)/16 = 0.875
    p_e = (8/16)*(8/16) + (8/16)*(8/16) = 0.25 + 0.25 = 0.50
    κ   = (0.875 − 0.50) / (1 − 0.50) = 0.375 / 0.5 = 0.75
    """
    annotations: list[Annotation] = []
    for item_id in range(16):
        if item_id < 7:
            # items 0-6: both pass
            a_label = "pass"
            b_label = "pass"
        elif item_id == 7:
            # item 7: A=pass, B=fail  (P→F disagreement)
            a_label = "pass"
            b_label = "fail"
        elif item_id == 8:
            # item 8: A=fail, B=pass  (F→P disagreement)
            a_label = "fail"
            b_label = "pass"
        else:
            # items 9-15: both fail
            a_label = "fail"
            b_label = "fail"

        annotations.append(
            Annotation(
                item_id=str(item_id),
                annotator_id=ANNOTATOR_A,
                dimension=DIMENSION,
                label=a_label,
            )
        )
        annotations.append(
            Annotation(
                item_id=str(item_id),
                annotator_id=ANNOTATOR_B,
                dimension=DIMENSION,
                label=b_label,
            )
        )

    return BatchAnnotations(
        batch_id="batch-kappa-075",
        closed=closed,
        annotations=annotations,
    )


def _build_perfect_agreement_batch() -> BatchAnnotations:
    """Return a BatchAnnotations object whose labels yield κ = 1.0 (perfect agreement).

    5 items: items 0-2 both pass, items 3-4 both fail.
    p_o = 1.0, p_e = (3/5)^2 + (2/5)^2 = 0.36 + 0.16 = 0.52
    κ = (1.0 − 0.52) / (1 − 0.52) = 1.0  (exact)
    """
    annotations: list[Annotation] = []
    for item_id in range(5):
        label = "pass" if item_id < 3 else "fail"
        annotations.append(
            Annotation(
                item_id=str(item_id),
                annotator_id=ANNOTATOR_A,
                dimension=DIMENSION,
                label=label,
            )
        )
        annotations.append(
            Annotation(
                item_id=str(item_id),
                annotator_id=ANNOTATOR_B,
                dimension=DIMENSION,
                label=label,
            )
        )

    return BatchAnnotations(
        batch_id="batch-perfect-agreement",
        closed=True,
        annotations=annotations,
    )


# ---------------------------------------------------------------------------
# TC-M3-10: κ computed only at closed batch boundary
# ---------------------------------------------------------------------------


def test_kappa_computed_only_at_closed_batch_boundary() -> None:
    """TC-M3-10 — R8: κ must NOT be computed on an open batch.

    Given an open (not-closed) batch with valid annotation data,
    When compute_kappa() is called,
    Then BatchNotClosedError is raised and no κ value is returned.

    Observable behavior: the function refuses to produce a result and the
    raised exception carries the batch_id so the caller knows which batch is
    still open.
    """
    open_batch = _build_kappa_075_batch(closed=False)

    with pytest.raises(BatchNotClosedError) as exc_info:
        compute_kappa(open_batch)

    # The error must identify the batch so callers can act on it
    assert open_batch.batch_id in str(exc_info.value), (
        "BatchNotClosedError must name the batch_id so the caller knows which batch "
        "is still open; got: {!r}".format(str(exc_info.value))
    )


# ---------------------------------------------------------------------------
# TC-M3-09: κ=0.75 blocks silver→gold promotion; payload carries κ vs threshold
# ---------------------------------------------------------------------------


def test_kappa_below_threshold_blocks_gold_promotion() -> None:
    """TC-M3-09 / TC-012 — R8: κ<0.8 must block silver→gold promotion.

    Given a closed golden set labeled by 2 SMEs with κ=0.75 (hand-computed,
    exact), When silver→gold promotion is attempted via promote_to_gold(),
    Then KappaBelowThresholdError is raised and the refusal payload carries:
      - kappa   = 0.75  (the computed agreement score)
      - threshold = 0.8 (the system-defined gate)
    """
    closed_batch = _build_kappa_075_batch(closed=True)
    result: KappaResult = compute_kappa(closed_batch)

    # Verify the fixture produces the expected κ (deterministic math check)
    assert abs(result.kappa - 0.75) < 1e-9, (
        f"Fixture must produce κ=0.75 exactly; got κ={result.kappa!r}"
    )

    with pytest.raises(KappaBelowThresholdError) as exc_info:
        promote_to_gold(result)

    err = exc_info.value
    assert abs(err.kappa - 0.75) < 1e-9, (
        f"Refusal payload must carry κ=0.75; got {err.kappa!r}"
    )
    assert abs(err.threshold - 0.8) < 1e-9, (
        f"Refusal payload must carry threshold=0.8; got {err.threshold!r}"
    )


# ---------------------------------------------------------------------------
# Positive case: κ≥0.8 set promotes successfully
# ---------------------------------------------------------------------------


def test_kappa_above_threshold_promotes_successfully() -> None:
    """R8 positive: κ=1.0 (perfect agreement) must reach silver→gold without error.

    Given a closed golden set where both annotators agree on every item (κ=1.0),
    When promote_to_gold() is called, Then it completes without raising an exception.
    """
    perfect_batch = _build_perfect_agreement_batch()
    result: KappaResult = compute_kappa(perfect_batch)

    assert result.kappa >= 0.8, (
        f"Perfect-agreement fixture must produce κ≥0.8; got {result.kappa!r}"
    )

    # Must NOT raise — promotion should succeed
    promote_to_gold(result)
