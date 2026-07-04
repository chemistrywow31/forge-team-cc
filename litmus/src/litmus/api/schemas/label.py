"""Pydantic schemas for annotator-view responses (R8, M3-T05).

Shapes defined here:
  ItemLabelView   — one item's labels for one annotator (no co-annotator field)
  AnnotatorView   — blind view returned by annotator_view service (R8)

The schema is intentionally structurally blind: no field is named with
'co_annotator', 'other_annotator', or 'co_label'. An absent field cannot be
accidentally populated by middleware or client code.

Source: spec-delta.md §R8; design.md §"API surface"; m3-kappa-promote.md §M3-T05.
Milestone: M3-T05.
"""

from __future__ import annotations

from pydantic import BaseModel


class ItemLabelView(BaseModel):
    """One item's labels for one annotator (no co-annotator fields).

    Fields:
        item_id: Stable identifier for the golden item.
        labels:  Mapping from dimension name to the annotator's label.
    """

    item_id: str
    labels: dict[str, str]


class AnnotatorView(BaseModel):
    """Blind annotator view — structurally omits co-annotator state (R8).

    This schema has NO field named with 'co_annotator', 'other_annotator',
    or 'co_label'. The blind guarantee is enforced at the schema level: the
    field simply does not exist, so no middleware, serialiser, or client code
    can accidentally populate or forward it.

    Fields:
        annotator_id: The identity of the annotator this view belongs to.
        items:        The annotator's own item labels.
    """

    annotator_id: str
    items: list[ItemLabelView] = []


class LabelDraftRequest(BaseModel):
    """Draft label save / submit request body (R24, M3-T08).

    Used for both PATCH /label/{token} (draft save / overwrite) and
    POST /label/{token}/submit (final submit, append-only after).

    Fields:
        item_id: Stable identifier for the item being labelled.
        verdict: Label verdict the annotator is assigning (PASS / FAIL / etc.).
        reason:  Optional reasoning text; may be updated on pre-submit edit.
    """

    item_id: str
    verdict: str
    reason: str | None = None
