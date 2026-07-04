"""golden/assignment.py — Server-controlled blind dual annotation (R8, M3-T05).

Design seam: this module is pure Python — no DB session, no network.  Callers
pass value objects assembled from the DB.  The ORM model (Assignment in
models.py) and migration (m3e_assignment.py) are the persistence layer; they
feed this module but are not imported here.

assign_dual:
    Server creates exactly 2 blind assignments.  The client supplies the
    annotator list only — no co-annotator pairing, no partner hint.  The
    returned Assignment objects never carry co_annotator_id.

annotator_view:
    Filters the golden-set annotations to the requesting annotator only.  The
    view is structurally (schema-level) blind: the co-annotator's identity and
    labels are omitted from the response object, not nulled.  No co-annotator
    string appears anywhere in the serialised output.

Source: spec-delta.md §R8; design.md §"Affected components" (server-controlled
dispatch); m3-kappa-promote.md §M3-T05; TC-M3-11/12.
Milestone: M3-T05.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from litmus.api.schemas.label import AnnotatorView, ItemLabelView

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


@dataclass(frozen=True)
class Assignment:
    """A server-created annotator assignment (R8 blind dual).

    Deliberately omits co_annotator_id: the server controls the pairing and
    must never expose it to the client (blind guarantee).

    Args:
        golden_set_id: Identifies the golden set this assignment belongs to.
        annotator_id:  The annotator assigned to this golden set.
        blind:         Always True for dual assignments (R8).
    """

    golden_set_id: str
    annotator_id: str
    blind: bool


@dataclass
class GoldenSetAnnotations:
    """All annotations for one golden set (value object for annotator_view).

    Args:
        set_id:      Stable identifier for the golden set.
        annotations: All Annotation records for this set.
    """

    set_id: str
    annotations: list[Annotation] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


def assign_dual(set_id: str, annotators: list[str]) -> list[Assignment]:
    """Create exactly two blind assignments server-side (R8 dual dispatch).

    The server decides the pairing; the client supplies only the annotator
    list.  Each returned Assignment is blind=True and carries no
    co_annotator_id field — revealing the co-annotator identity would allow
    clients to bypass the blind guarantee by reading the response object.

    Args:
        set_id:     Stable identifier for the golden set.
        annotators: List of exactly 2 annotator ids.

    Returns:
        List of 2 Assignment objects, one per annotator, each blind=True.

    Raises:
        ValueError: If annotators does not contain exactly 2 entries.
    """
    if len(annotators) != 2:  # noqa: PLR2004
        raise ValueError(f"assign_dual requires exactly 2 annotators; got {len(annotators)}")
    return [
        Assignment(golden_set_id=set_id, annotator_id=ann_id, blind=True) for ann_id in annotators
    ]


def annotator_view(data: GoldenSetAnnotations, annotator_id: str) -> AnnotatorView:
    """Return a blind view of a golden set for one annotator (R8 blind guarantee).

    The view contains only the requesting annotator's own labels.  The
    co-annotator's identity and labels are structurally absent — not null,
    not empty, but absent from the schema.  No co-annotator string appears
    anywhere in the serialised output (verified by model_dump() string scan
    in TC-M3-11).

    Args:
        data:          GoldenSetAnnotations for the golden set.
        annotator_id:  The annotator whose view is requested.

    Returns:
        AnnotatorView containing only the annotator's own item labels.
    """
    # Group own annotations: item_id → {dimension: label}
    own: dict[str, dict[str, str]] = {}
    for ann in data.annotations:
        if ann.annotator_id == annotator_id:
            if ann.item_id not in own:
                own[ann.item_id] = {}
            own[ann.item_id][ann.dimension] = ann.label

    items = [ItemLabelView(item_id=iid, labels=lbls) for iid, lbls in own.items()]
    return AnnotatorView(annotator_id=annotator_id, items=items)
