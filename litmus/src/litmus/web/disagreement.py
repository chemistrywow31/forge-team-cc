"""SSR disagreement queue router — post-batch-close κ-ordered review (R24, M3-T09).

Routes:
  GET /label/{token}/disagreement  κ-failing dimensions first; dual labels side-by-side.

Opens only after batch close (spec §8.5 — 歧見審視:批次關閉後開放).
Returns 409 Conflict when the batch is not yet closed.
Marks dimensions with κ < 0.6 as needing rubric revision (spec §8.5, §9.4).

Source: spec-delta.md §R24; design.md §8.5; m3-labelform-review.md §M3-T09.
Milestone: M3-T09.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

from litmus.golden.kappa import BatchAnnotations, compute_kappa
from litmus.web.capability import verify

router = APIRouter()

_TEMPLATES_DIR: Path = Path(__file__).parent / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)

# κ < 0.6 → needs rubric revision (R24 spec §8.5 — κ<0.6 → 標記需 rubric 修訂)
_KAPPA_REVISION_THRESHOLD: float = 0.6
_SCOPE_MIN_PARTS = 3  # "task:{batch_id}:{annotator_id}"


# ---------------------------------------------------------------------------
# Value objects
# ---------------------------------------------------------------------------


@dataclass
class DisagreementItem:
    """One item's dual labels for a single dimension (side-by-side view).

    Args:
        item_id:      Stable golden-item identifier.
        label_a:      Label assigned by annotator_a.
        annotator_a:  First annotator identity (sorted lexicographically).
        label_b:      Label assigned by annotator_b.
        annotator_b:  Second annotator identity.
    """

    item_id: str
    label_a: str
    annotator_a: str
    label_b: str
    annotator_b: str


@dataclass
class DimensionQueue:
    """A dimension's disagreement summary with κ and dual-label item pairs.

    Args:
        dimension:             Evaluation dimension name.
        kappa:                 Per-dimension Cohen's κ.
        needs_rubric_revision: True when kappa < 0.6 (R24 rubric-revision flag).
        items:                 Paired item labels, one per golden item.
    """

    dimension: str
    kappa: float
    needs_rubric_revision: bool
    items: list[DisagreementItem] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Business logic
# ---------------------------------------------------------------------------


def build_queue(batch: BatchAnnotations) -> list[DimensionQueue]:
    """Build the κ-ascending disagreement queue from a closed batch.

    Refuses if the batch is not closed (R24 — queue opens only after batch close).
    Dimensions are sorted by κ ascending (κ-failing dimensions first).
    Dimensions with κ < 0.6 are flagged with needs_rubric_revision=True.

    Args:
        batch: A BatchAnnotations instance.  Must have ``closed=True``.

    Returns:
        List of DimensionQueue sorted by kappa ascending.

    Raises:
        HTTPException(409): if batch.closed is False.
    """
    if not batch.closed:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "batch_not_closed",
                "reason": (
                    "Disagreement queue opens only after batch close "
                    "(R24, spec §8.5 — 歧見審視:批次關閉後開放)"
                ),
            },
        )

    result = compute_kappa(batch)

    # Group: dimension → item_id → annotator_id → label
    by_dim: dict[str, dict[str, dict[str, str]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for ann in batch.annotations:
        by_dim[ann.dimension][ann.item_id][ann.annotator_id] = ann.label

    queue: list[DimensionQueue] = []
    for dim, kappa_val in result.per_dimension.items():
        items_map = by_dim.get(dim, {})

        # Identify both annotators for this dimension (sorted for determinism)
        annotators: list[str] = sorted(
            {ann_id for ann_map in items_map.values() for ann_id in ann_map}
        )
        ann_a = annotators[0] if len(annotators) > 0 else "annotator-a"
        ann_b = annotators[1] if len(annotators) > 1 else "annotator-b"

        pairs: list[DisagreementItem] = [
            DisagreementItem(
                item_id=item_id,
                label_a=ann_map.get(ann_a, "—"),
                annotator_a=ann_a,
                label_b=ann_map.get(ann_b, "—"),
                annotator_b=ann_b,
            )
            for item_id, ann_map in sorted(items_map.items())
        ]

        queue.append(
            DimensionQueue(
                dimension=dim,
                kappa=kappa_val,
                needs_rubric_revision=(kappa_val < _KAPPA_REVISION_THRESHOLD),
                items=pairs,
            )
        )

    # κ-ascending sort: lowest κ (most disagreement) first
    queue.sort(key=lambda dq: dq.kappa)
    return queue


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------


@router.get("/label/{token}/disagreement", response_class=HTMLResponse)
def get_disagreement_queue(token: str, request: Request) -> HTMLResponse:
    """GET /label/{token}/disagreement — post-batch-close disagreement queue (R24).

    Returns 409 when the batch is not yet closed (spec §8.5 — 批次關閉後開放).
    After close: dimensions ordered by κ ascending; dual labels side-by-side with
    rubric anchors; κ < 0.6 dimensions flagged with 'needs rubric revision'.
    """
    scope = verify(token)

    # Scope format: "task:{batch_id}:{annotator_id}"
    parts = scope.split(":")
    batch_id = parts[1] if len(parts) >= _SCOPE_MIN_PARTS else scope

    # Resolve batch from app state (set by closed_batch_label_client fixture / M3-T09 caller)
    disagreement_batch: BatchAnnotations | None = getattr(
        request.app.state, "disagreement_batch", None
    )

    if disagreement_batch is None or disagreement_batch.batch_id != batch_id:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "batch_not_closed",
                "reason": (
                    f"Disagreement queue for batch {batch_id!r} is not yet open; "
                    "close the batch first (R24, spec §8.5 — 歧見審視:批次關閉後開放)"
                ),
            },
        )

    queue = build_queue(disagreement_batch)

    tmpl = _JINJA_ENV.get_template("disagreement_queue.html")
    html = tmpl.render(queue=queue, batch_id=batch_id, scope=scope)
    return HTMLResponse(content=html)
