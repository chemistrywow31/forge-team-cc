"""golden/kappa.py — Inter-annotator Cohen's κ compute + silver→gold promotion guard (R8).

Compute Cohen's κ only at a closed batch boundary.  A set whose aggregate κ is
below 0.8 is blocked from silver→gold promotion; the refusal carries both the
computed κ and the 0.8 threshold so CLI and Web can render the same payload (R21).

Design seam: this module is pure Python — no DB session, no network.  Callers
pass a ``BatchAnnotations`` value object assembled from the DB.  The ORM models
(Annotation, AnnotationBatch) and migration (m3d_annotation.py) are M3-T04's
persistence layer; they feed this module but are not imported here.

Source: spec-delta.md §R8; design.md §"Data model" (golden_item.kappa, annotation
labels JSONB); m3-kappa-promote.md §M3-T04.
Milestone: M3-T04.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

# Silver→gold promotion threshold (R8 gate).
KAPPA_THRESHOLD: float = 0.8


# ---------------------------------------------------------------------------
# Value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Annotation:
    """One annotator's label for one item on one dimension.

    Args:
        item_id:      Stable identifier for the golden item (string form).
        annotator_id: Identity of the annotator (e.g. "annotator_A").
        dimension:    Evaluation dimension name (e.g. "quality").
        label:        Categorical label assigned (e.g. "pass" | "fail").
    """

    item_id: str
    annotator_id: str
    dimension: str
    label: str


@dataclass
class BatchAnnotations:
    """A collection of annotations belonging to one batch.

    Args:
        batch_id:    Stable identifier for the batch (string form).
        closed:      True iff the batch boundary has been closed; κ may only
                     be computed on a closed batch (R8 batch-boundary-only).
        annotations: All Annotation records in this batch.
    """

    batch_id: str
    closed: bool
    annotations: list[Annotation] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Result + error types
# ---------------------------------------------------------------------------


@dataclass
class KappaResult:
    """Outcome of a successful κ computation.

    Attributes:
        kappa:         Aggregate Cohen's κ across all dimensions (mean of
                       per-dimension kappas).
        batch_id:      Identifies the batch this result was computed from.
        per_dimension: Mapping from dimension name to its Cohen's κ value.
    """

    kappa: float
    batch_id: str
    per_dimension: dict[str, float] = field(default_factory=dict)


class BatchNotClosedError(Exception):
    """Raised when κ computation is attempted on an open (not-closed) batch (R8).

    The error message includes the ``batch_id`` so callers know which batch
    must be closed before κ can be computed.

    Attributes:
        batch_id: The identifier of the batch that is not yet closed.
    """

    def __init__(self, batch_id: str) -> None:
        super().__init__(
            f"Batch {batch_id!r} is not closed; "
            f"κ can only be computed at a closed batch boundary (R8)."
        )
        self.batch_id = batch_id


class KappaBelowThresholdError(Exception):
    """Raised when silver→gold promotion is blocked because κ < 0.8 (R8).

    The exception carries both the computed κ and the 0.8 threshold so the
    caller can surface the full refusal payload (CLI + Web parity, R21).

    Attributes:
        kappa:     The computed aggregate Cohen's κ value.
        threshold: The promotion gate (always 0.8 per R8).
    """

    def __init__(self, kappa: float, threshold: float) -> None:
        super().__init__(
            f"κ={kappa!r} is below the silver→gold promotion threshold "
            f"{threshold!r}; promotion blocked (R8)."
        )
        self.kappa = kappa
        self.threshold = threshold


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


def _cohen_kappa_for_pairs(pairs: list[tuple[str, str]]) -> float:
    """Return Cohen's κ for a list of (annotator_A_label, annotator_B_label) pairs.

    Formula:
        p_o = observed agreement proportion
        p_e = expected agreement by chance (sum over categories of
              (A's marginal proportion) * (B's marginal proportion))
        κ   = (p_o − p_e) / (1 − p_e)

    Special case: when p_e == 1.0 (all labels are the same class for both
    annotators) the denominator collapses to 0; κ is conventionally defined as
    1.0 in that edge case because p_o must also equal 1.0.

    Args:
        pairs: Non-empty list of (label_A, label_B) tuples.

    Returns:
        Cohen's κ in [−1, 1].
    """
    n = len(pairs)
    # Observed agreement
    p_o = sum(1 for a, b in pairs if a == b) / n

    # All distinct labels seen across both annotators
    all_labels: set[str] = set()
    for a, b in pairs:
        all_labels.add(a)
        all_labels.add(b)

    # Expected agreement
    p_e = 0.0
    for label in all_labels:
        prop_a = sum(1 for a, _b in pairs if a == label) / n
        prop_b = sum(1 for _a, b in pairs if b == label) / n
        p_e += prop_a * prop_b

    if p_e >= 1.0:
        # Edge case: only one label used by both annotators; κ = 1 by convention.
        return 1.0

    return (p_o - p_e) / (1.0 - p_e)


def compute_kappa(batch: BatchAnnotations) -> KappaResult:
    """Compute inter-annotator Cohen's κ for a closed batch (R8 batch-boundary-only).

    This function refuses to compute κ for an open batch — the caller must close
    the batch boundary first.

    For each dimension the annotated items are matched by item_id and the
    two annotators' labels are compared using Cohen's κ formula.  The aggregate
    κ is the unweighted mean across all dimensions.

    Args:
        batch: A ``BatchAnnotations`` instance.  Must have ``closed=True``.

    Returns:
        ``KappaResult`` carrying the aggregate κ and per-dimension breakdown.

    Raises:
        BatchNotClosedError: If ``batch.closed`` is ``False``.
        ValueError:          If a dimension has fewer or more than 2 annotators,
                             or if no annotations are present.
    """
    if not batch.closed:
        raise BatchNotClosedError(batch.batch_id)

    # Group: dimension → item_id → annotator_id → label
    by_dim: dict[str, dict[str, dict[str, str]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for ann in batch.annotations:
        by_dim[ann.dimension][ann.item_id][ann.annotator_id] = ann.label

    if not by_dim:
        raise ValueError("No annotations found in the batch; cannot compute κ.")

    per_dimension: dict[str, float] = {}

    for dim, items in by_dim.items():
        # Identify the two annotators for this dimension
        annotators: set[str] = set()
        for ann_map in items.values():
            annotators.update(ann_map.keys())

        if len(annotators) != 2:  # noqa: PLR2004
            raise ValueError(
                f"Dimension {dim!r} must have exactly 2 annotators for Cohen's κ; "
                f"found {len(annotators)}: {sorted(annotators)!r}"
            )

        ann_a, ann_b = sorted(annotators)

        # Build paired label list (items both annotators labeled)
        pairs: list[tuple[str, str]] = []
        for ann_map in items.values():
            if ann_a in ann_map and ann_b in ann_map:
                pairs.append((ann_map[ann_a], ann_map[ann_b]))

        if not pairs:
            raise ValueError(
                f"Dimension {dim!r} has no items labeled by both annotators; "
                f"cannot compute κ."
            )

        per_dimension[dim] = _cohen_kappa_for_pairs(pairs)

    # Aggregate κ = unweighted mean across dimensions
    aggregate = sum(per_dimension.values()) / len(per_dimension)

    return KappaResult(
        kappa=aggregate,
        batch_id=batch.batch_id,
        per_dimension=per_dimension,
    )


def promote_to_gold(result: KappaResult) -> None:
    """Guard: allow silver→gold promotion only when aggregate κ ≥ 0.8 (R8).

    Args:
        result: A ``KappaResult`` from ``compute_kappa``.

    Raises:
        KappaBelowThresholdError: When ``result.kappa < 0.8``, carrying κ and
                                  threshold=0.8 for the refusal payload (R8, R21).
    """
    if result.kappa < KAPPA_THRESHOLD:
        raise KappaBelowThresholdError(kappa=result.kappa, threshold=KAPPA_THRESHOLD)
