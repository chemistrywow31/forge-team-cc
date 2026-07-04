"""Unit tests for golden/assignment.py — R8 server-controlled blind dual annotation (M3-T05r).

TC-M3-12 (server dual-assign):
    Given a golden set with annotators A and B,
    When assign_dual(set_id, annotators=[A, B]) is called,
    Then exactly 2 Assignment objects are returned (each with blind=True) and the
    client supplies only the annotator list — never the co-annotator pairing.
    The Assignment schema must not carry a co_annotator_id field.

TC-M3-11 (blind):
    Given a golden set with both A's and B's annotations (deliberate disagreements
    on items 0 and 1 to make label-leak detectable),
    When annotator_view(data, A) is called,
    Then:
      • A's own labels appear for each item.
      • B's annotator identity and labels are structurally absent from the result
        (key absent, not null or empty — schema-level omission).
    Symmetric assertion holds for B.

Schema-level structural assertion (dispatch requirement):
    AnnotatorView Pydantic model must have NO field named with
    'co_annotator', 'other_annotator', or 'co_label'.

Fixture — 3 items, 1 dimension ("quality"), 2 annotators, hand-designed:
    item-0: A=pass, B=fail   ← deliberate disagreement: leak detectable for both sides
    item-1: A=fail, B=pass   ← deliberate disagreement: symmetric
    item-2: A=pass, B=pass   ← agreement (control item)

Import of litmus.golden.assignment (absent until M3-T05 GREEN) raises
ModuleNotFoundError — that is the expected RED failure for this task.
"""

from __future__ import annotations

import pytest

# RED: litmus.golden.assignment does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.golden.assignment'
from litmus.golden.assignment import (
    Annotation,
    Assignment,
    GoldenSetAnnotations,
    assign_dual,
    annotator_view,
)

# litmus.api.schemas.label also does not exist yet (created by M3-T05).
# The first import above will fail first; this is here for completeness at GREEN.
from litmus.api.schemas.label import AnnotatorView

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ANNOTATOR_A = "annotator_A"
ANNOTATOR_B = "annotator_B"
SET_ID = "golden-set-01"
DIMENSION = "quality"


# ---------------------------------------------------------------------------
# Fixture builder
# ---------------------------------------------------------------------------


def _build_seed() -> GoldenSetAnnotations:
    """Return a GoldenSetAnnotations with A's and B's labels for 3 items.

    item-0: A=pass, B=fail  (disagreement — leak is detectable on both sides)
    item-1: A=fail, B=pass  (disagreement — symmetric)
    item-2: A=pass, B=pass  (agreement — control)
    """
    return GoldenSetAnnotations(
        set_id=SET_ID,
        annotations=[
            Annotation(
                item_id="item-0",
                annotator_id=ANNOTATOR_A,
                dimension=DIMENSION,
                label="pass",
            ),
            Annotation(
                item_id="item-0",
                annotator_id=ANNOTATOR_B,
                dimension=DIMENSION,
                label="fail",
            ),
            Annotation(
                item_id="item-1",
                annotator_id=ANNOTATOR_A,
                dimension=DIMENSION,
                label="fail",
            ),
            Annotation(
                item_id="item-1",
                annotator_id=ANNOTATOR_B,
                dimension=DIMENSION,
                label="pass",
            ),
            Annotation(
                item_id="item-2",
                annotator_id=ANNOTATOR_A,
                dimension=DIMENSION,
                label="pass",
            ),
            Annotation(
                item_id="item-2",
                annotator_id=ANNOTATOR_B,
                dimension=DIMENSION,
                label="pass",
            ),
        ],
    )


# ---------------------------------------------------------------------------
# TC-M3-12: server dual-assign
# ---------------------------------------------------------------------------


def test_assign_dual_server_creates_two_blind_assignments() -> None:
    """TC-M3-12 — R8: assign_dual must create exactly 2 blind assignments server-side.

    Given a golden set id and the annotator list [A, B],
    When assign_dual(set_id, [A, B]) is called (client provides only annotator
    ids — no co-annotator pairing, no partner hint),
    Then exactly 2 Assignment objects are returned, each with blind=True,
    each referencing the correct set_id, and together covering both annotators.
    """
    assignments = assign_dual(SET_ID, [ANNOTATOR_A, ANNOTATOR_B])

    assert len(assignments) == 2, (
        f"assign_dual must return exactly 2 assignments (one per annotator); "
        f"got {len(assignments)}"
    )

    annotator_ids = {a.annotator_id for a in assignments}
    assert annotator_ids == {ANNOTATOR_A, ANNOTATOR_B}, (
        f"Assignments must cover both annotators A and B; got {annotator_ids!r}"
    )

    for assignment in assignments:
        assert assignment.blind is True, (
            f"Every assignment from assign_dual must be blind=True; "
            f"annotator_id={assignment.annotator_id!r} has blind={assignment.blind!r}"
        )
        assert assignment.golden_set_id == SET_ID, (
            f"Assignment must record the correct set_id={SET_ID!r}; "
            f"got {assignment.golden_set_id!r}"
        )


def test_assign_dual_assignment_schema_omits_co_annotator_identity() -> None:
    """TC-M3-12 structural — R8: Assignment must not expose the co-annotator's identity.

    The server controls the pairing; the Assignment record returned to the caller
    must never carry co_annotator_id or any equivalent field — that would let a
    client bypass the blind guarantee by reading the response object.
    """
    assignments = assign_dual(SET_ID, [ANNOTATOR_A, ANNOTATOR_B])
    assert assignments, "assign_dual must return at least one assignment"

    sample = assignments[0]
    assert not hasattr(sample, "co_annotator_id"), (
        "Assignment must not expose a co_annotator_id field — "
        "the server controls the pairing and must never reveal it to the client"
    )


# ---------------------------------------------------------------------------
# TC-M3-11: annotator_view — schema-level structural blind guarantee
# ---------------------------------------------------------------------------


def test_annotator_view_schema_has_no_co_annotator_fields() -> None:
    """TC-M3-11 schema-level — R8: AnnotatorView must structurally omit co-annotator fields.

    Given the AnnotatorView Pydantic model,
    When its declared field names are inspected,
    Then NO field is named with 'co_annotator', 'other_annotator', or 'co_label'.

    This is a schema-level (type-level) structural assertion: the field must be
    absent from the model definition, not merely null or empty in a response
    instance.  An absent field cannot be accidentally populated or forwarded by
    middleware, serialisers, or client code.
    """
    co_annotator_keywords = ("co_annotator", "other_annotator", "co_label")
    leak_fields = [
        f
        for f in AnnotatorView.model_fields
        if any(kw in f.lower() for kw in co_annotator_keywords)
    ]
    assert leak_fields == [], (
        f"AnnotatorView schema must have no co-annotator fields (blind guarantee); "
        f"found: {leak_fields!r}"
    )


# ---------------------------------------------------------------------------
# TC-M3-11: annotator_view — instance-level blind guarantee (A side)
# ---------------------------------------------------------------------------


def test_annotator_view_for_A_contains_only_own_labels() -> None:
    """TC-M3-11 — R8: annotator_view for A must return A's own labels, not B's.

    Given a golden set with deliberate label disagreements on items 0 and 1,
    When annotator_view(seed, ANNOTATOR_A) is called,
    Then:
      - The view's annotator_id is A.
      - B's annotator identity is structurally absent from the serialised view.
      - For item-0: the label is 'pass' (A's own label, not B's 'fail').
      - For item-1: the label is 'fail' (A's own label, not B's 'pass').
    """
    seed = _build_seed()
    view = annotator_view(seed, ANNOTATOR_A)

    assert view.annotator_id == ANNOTATOR_A, (
        f"annotator_view must identify A; got annotator_id={view.annotator_id!r}"
    )

    # B's annotator string must be absent everywhere in the serialised view.
    # model_dump() includes all nested structures.
    view_dict = view.model_dump()
    view_repr = str(view_dict)
    assert ANNOTATOR_B not in view_repr, (
        f"Co-annotator {ANNOTATOR_B!r} must be structurally absent from A's view "
        f"(key absent, not null or empty — blind guarantee at serialisation level)"
    )

    # Correct-label check on disagreement items: A's label must appear, not B's.
    item_labels = _item_labels_from_view(view_dict)
    assert item_labels.get("item-0") == "pass", (
        f"item-0 in A's view must show 'pass' (A's own label); "
        f"got {item_labels.get('item-0')!r}"
    )
    assert item_labels.get("item-1") == "fail", (
        f"item-1 in A's view must show 'fail' (A's own label); "
        f"got {item_labels.get('item-1')!r}"
    )


# ---------------------------------------------------------------------------
# TC-M3-11 symmetric: annotator_view — instance-level blind guarantee (B side)
# ---------------------------------------------------------------------------


def test_annotator_view_for_B_contains_only_own_labels() -> None:
    """TC-M3-11 symmetric — R8: annotator_view for B must return B's own labels, not A's.

    Mirror of the A test.  Given the same seed,
    When annotator_view(seed, ANNOTATOR_B) is called,
    Then B's own labels appear and A's identity/labels are structurally absent.
    """
    seed = _build_seed()
    view = annotator_view(seed, ANNOTATOR_B)

    assert view.annotator_id == ANNOTATOR_B, (
        f"annotator_view must identify B; got annotator_id={view.annotator_id!r}"
    )

    view_dict = view.model_dump()
    view_repr = str(view_dict)
    assert ANNOTATOR_A not in view_repr, (
        f"Co-annotator {ANNOTATOR_A!r} must be structurally absent from B's view"
    )

    item_labels = _item_labels_from_view(view_dict)
    assert item_labels.get("item-0") == "fail", (
        f"item-0 in B's view must show 'fail' (B's own label); "
        f"got {item_labels.get('item-0')!r}"
    )
    assert item_labels.get("item-1") == "pass", (
        f"item-1 in B's view must show 'pass' (B's own label); "
        f"got {item_labels.get('item-1')!r}"
    )


# ---------------------------------------------------------------------------
# Test helper
# ---------------------------------------------------------------------------


def _item_labels_from_view(view_dict: dict) -> dict[str, str]:
    """Extract {item_id: label} for the single test dimension from a serialised AnnotatorView.

    Expected schema shape (implementer must match):
        AnnotatorView.items: list[{item_id: str, labels: {dimension: label}}]

    Returns an empty dict if the shape does not match — the calling assertion
    will then fail with a clear message rather than an AttributeError.
    """
    result: dict[str, str] = {}
    for item in view_dict.get("items", []):
        item_id = item.get("item_id", "")
        labels: dict[str, str] = item.get("labels", {})
        if item_id and labels:
            # Take the label for our test dimension; fall back to first value.
            result[item_id] = labels.get(DIMENSION, next(iter(labels.values()), ""))
    return result
