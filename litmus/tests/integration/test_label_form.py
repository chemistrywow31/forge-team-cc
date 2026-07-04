"""Integration tests — SME label form: signed-capability access (M3-T07r, GREEN)
+ append-only submit (M3-T08r, RED)
+ disagreement queue after batch close (M3-T09r, RED).

TC-M3-15 (R24, capability signature — M3-T07r, GREEN):
  - valid signed capability URL → HTTP 200 + <form> + rubric side-panel markup
  - tampered HMAC signature → 403, no form rendered
  - expired token (ttl=0) → 403, no form rendered
  - rendered view structurally omits co-annotator label fields (blind boundary)

TC-013 (R8, blind dispatch at HTTP boundary — GREEN):
  - annotator A's HTTP response contains no annotator B identity or labels
    (structurally absent, not null — asserted at the HTTP layer)

TC-M3-16 (R24, append-only submit — M3-T08r, RED):
  - pre-submit draft save and overwrite allowed (form-side undo)
  - POST /label/{token}/submit → append-only; PATCH after submit rejected
  - same capability link resumes draft progress after session interruption
  - κ not computed during active labeling (batch-boundary-only, not live)

RED anchor (M3-T07r — resolved): litmus.web.* exists since M3-T07; those 5 tests GREEN.
RED anchor (M3-T08r): POST /label/{token}/submit and PATCH /label/{token} absent
until M3-T08. Four M3-T08r tests fail for the right reason (404/405, not import err).

Requirements: R24 (signed link, append-only, blind/dual server-controlled); R8 (blind).
Source: spec-delta.md §R24 §R8; design.md §8.5; m3-labelform-core.md §M3-T07r §M3-T08r.
Author: test-engineer, M3-T07r 2026-07-04, M3-T08r 2026-07-04.
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# RED anchor — both imports will raise ModuleNotFoundError until M3-T07 lands.
# pytest reports a collection error for this module; $? != 0 confirms RED.
# ---------------------------------------------------------------------------
from litmus.web.capability import sign  # RED anchor: litmus.web.capability absent
from litmus.web.label_form import (
    router as label_form_router,  # noqa: F401  # RED anchor: litmus.web.label_form absent
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_TEST_SECRET = "test-secret-m3t07r"
_GOLDEN_SET_ID = "gs-fixture-01"
_ANNOTATOR_A = "annotator-a"
_ANNOTATOR_B = "annotator-b"
# Scope encodes which golden-set + which annotator this capability link is for.
# Format mirrors the design.md §"CLI command map": dataset label --assign output.
_SCOPE_A = f"task:{_GOLDEN_SET_ID}:{_ANNOTATOR_A}"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def capability_secret(monkeypatch: pytest.MonkeyPatch) -> str:
    """Inject the HMAC secret into env so sign() and the server verifier share it.

    The capability module reads LITMUS_CAPABILITY_SECRET from config; monkeypatch
    ensures the same value is in effect for both token issuance and verification
    without touching any real secret store (BC4 — no SSO, no external IdP).
    """
    monkeypatch.setenv("LITMUS_CAPABILITY_SECRET", _TEST_SECRET)
    return _TEST_SECRET


@pytest.fixture()
def label_client(pg_url: str, capability_secret: str) -> TestClient:
    """TestClient wired to the app with a live ephemeral DB and the HMAC secret.

    The DB fixture is session-scoped (pg_url) so the container is reused across
    tests; the client itself is function-scoped so each test gets a fresh ASGI
    lifecycle (no router-level state leaks between tests).
    """
    from litmus.api.app import create_app

    return TestClient(create_app(database_url=pg_url))


@pytest.fixture()
def valid_token(capability_secret: str) -> str:
    """A correctly-signed HMAC capability token for annotator-A, TTL = 1 hour."""
    return sign(scope=_SCOPE_A, ttl=3600)


# ---------------------------------------------------------------------------
# TC-M3-15 arm 1 — valid signed-URL renders the SME label form (R24)
# ---------------------------------------------------------------------------


def test_valid_capability_link_renders_form(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-15): valid HMAC-signed capability link → HTTP 200 + form markup.

    The response must include a <form> element (per-item card) and rubric anchors
    in the side panel (design.md §8.5 — rubric 側欄).
    """
    response = label_client.get(f"/label/{valid_token}")
    assert response.status_code == 200, (
        f"Valid capability token must yield HTTP 200; got {response.status_code}"
    )
    body = response.text
    assert "<form" in body, "<form> element must be present in the rendered HTML"
    # Rubric side-panel: spec §8.5 requires rubric anchors adjacent to item cards
    assert "rubric" in body.lower(), (
        "Rubric side-panel anchor must appear in the label form response"
    )


# ---------------------------------------------------------------------------
# TC-M3-15 arm 2 — tampered HMAC signature → 403 (R24)
# ---------------------------------------------------------------------------


def test_tampered_signature_rejected(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-15): a token with a corrupted signature is rejected with 403.

    Corrupting the last 6 characters of the token invalidates the HMAC signature.
    The server must return 403 and must not render any <form> element.
    """
    tampered = valid_token[:-6] + "ZZZZZZ"
    response = label_client.get(f"/label/{tampered}")
    assert response.status_code == 403, (
        f"Tampered token must be rejected with HTTP 403; got {response.status_code}"
    )
    assert "<form" not in response.text, (
        "Label form must not be rendered for a tampered capability token"
    )


# ---------------------------------------------------------------------------
# TC-M3-15 arm 3 — expired token → 403 (R24)
# ---------------------------------------------------------------------------


def test_expired_capability_rejected(
    label_client: TestClient,
    capability_secret: str,
) -> None:
    """R24 (TC-M3-15): a token signed with ttl=0 is rejected with 403 immediately.

    TTL=0 means the token expires at the moment it is issued.  The server must
    enforce expiry at verify time and return 403, not 200.
    """
    expired_token = sign(scope=_SCOPE_A, ttl=0)
    time.sleep(0.05)  # ensure at least one sub-second clock tick elapses
    response = label_client.get(f"/label/{expired_token}")
    assert response.status_code == 403, (
        f"Expired token must be rejected with HTTP 403; got {response.status_code}"
    )
    assert "<form" not in response.text, (
        "Label form must not be rendered for an expired capability token"
    )


# ---------------------------------------------------------------------------
# TC-M3-15 arm 4 / TC-013 cross-ref — blind view at HTTP boundary (R24, R8)
# ---------------------------------------------------------------------------


def test_form_view_omits_co_annotator_labels(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24/R8 (TC-M3-15 + TC-013 cross-ref): no co-annotator fields in the HTTP response.

    The label form delegates item data to annotator_view (M3-T05), which is
    structurally blind: the co-annotator schema fields simply do not exist
    (spec-delta §R8; schemas/label.py AnnotatorView).  This test re-asserts
    the blind guarantee at the HTTP boundary — the rendered HTML must not
    contain any co-annotator field name, not even as a null or empty value.
    """
    response = label_client.get(f"/label/{valid_token}")
    assert response.status_code == 200
    body = response.text.lower()
    for forbidden in ("co_annotator", "other_annotator", "co_label"):
        assert forbidden not in body, (
            f"Blind-boundary violation: '{forbidden}' present in label-form HTTP response"
        )


# ---------------------------------------------------------------------------
# TC-013 — Server-controlled blind: annotator A's view exposes no B data (R8)
# ---------------------------------------------------------------------------


def test_blind_annotation_server_does_not_expose_other_labels(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R8 (TC-013): annotator A's HTTP response structurally omits annotator B's data.

    The token scope identifies annotator-A.  The rendered page must contain no
    reference to annotator-B's identity or labels — not null, not empty, but
    structurally absent (spec-delta §R8: server does not expose the other
    annotator's labels; blind dispatch enforced server-side).
    """
    response = label_client.get(f"/label/{valid_token}")
    assert response.status_code == 200
    body = response.text.lower()
    # B's annotator identity must not appear anywhere in A's form view
    for b_pattern in (_ANNOTATOR_B, "co_annotator", "other_annotator", "co_label"):
        assert b_pattern not in body, (
            f"Co-annotator B data leaked into annotator A's label form: '{b_pattern}' found"
        )


# ---------------------------------------------------------------------------
# M3-T08r — TC-M3-16: pre-submit edit + append-only submit (R24)
# ---------------------------------------------------------------------------
#
# Scenarios (spec-delta.md §R24, spec §8.5; m3-labelform-core.md §M3-T08r):
#   1. pre-submit revision allowed (form-side undo)
#   2. post-submit append-only (correction = new round, no UPDATE path)
#   3. interrupted-session resume via same capability link
#   4. batch-boundary κ only — no live κ during labeling
#
# RED anchor: PATCH /label/{token} and POST /label/{token}/submit absent until
# M3-T08. All four tests fail for the right reason (405/404 on missing routes).
# litmus.web.* exists (M3-T07 done), so failure is NOT an import error.
# ---------------------------------------------------------------------------

_DRAFT_ITEM_ID = "item-draft-01"  # item fixture for M3-T08r draft/submit tests
_DRAFT_INITIAL: dict[str, str] = {
    "item_id": _DRAFT_ITEM_ID,
    "verdict": "PASS",
    "reason": "initial draft answer",
}
_DRAFT_EDIT: dict[str, str] = {
    "item_id": _DRAFT_ITEM_ID,
    "verdict": "FAIL",
    "reason": "revised — form-side undo",
}
_DRAFT_SUBMIT: dict[str, str] = {
    "item_id": _DRAFT_ITEM_ID,
    "verdict": "PASS",
    "reason": "final submitted answer",
}


def test_pre_submit_edit_allowed(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-16): draft label can be saved and overwritten before final submit.

    Spec §8.5 — 送出前上一題可改 (form-side undo permitted before submit).
    PATCH /label/{token} MUST accept draft-save payloads and allow the
    verdict/reason to be overwritten by a subsequent PATCH before submit.
    """
    # Save initial draft answer
    r1 = label_client.patch(f"/label/{valid_token}", json=_DRAFT_INITIAL)
    assert r1.status_code in (200, 204), (
        f"Draft save before submit must succeed (200/204); got {r1.status_code}"
    )

    # Overwrite the draft (form-side undo: change verdict to FAIL)
    r2 = label_client.patch(f"/label/{valid_token}", json=_DRAFT_EDIT)
    assert r2.status_code in (200, 204), (
        f"Pre-submit draft overwrite must succeed (200/204); got {r2.status_code}"
    )

    # GET must still render the form after a draft edit (resume-safe)
    r3 = label_client.get(f"/label/{valid_token}")
    assert r3.status_code == 200, (
        "Form must remain accessible via GET after a pre-submit draft edit"
    )


def test_submitted_label_is_append_only(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-16): after submit the annotation is append-only; no UPDATE path.

    Spec §8.5 — 送出後 append-only; 更正走新一輪 (correction = new round).
    1. POST /label/{token}/submit writes the annotation and succeeds (2xx or PRG).
    2. A subsequent PATCH (in-place mutation) MUST be rejected (409/422/403).
    3. The form via GET remains accessible (read-only view) after submit.
    """
    # Step 1: final submit
    r_submit = label_client.post(f"/label/{valid_token}/submit", json=_DRAFT_SUBMIT)
    assert r_submit.status_code in (200, 201, 302), (
        f"POST /submit must succeed (2xx or PRG redirect); got {r_submit.status_code}"
    )

    # Step 2: attempt in-place mutation after submit — must be rejected
    mutate_payload = {
        "item_id": _DRAFT_ITEM_ID,
        "verdict": "FAIL",
        "reason": "unauthorized update attempt",
    }
    r_mutate = label_client.patch(f"/label/{valid_token}", json=mutate_payload)
    assert r_mutate.status_code in (409, 422, 403), (
        "In-place mutation of submitted annotation must be rejected "
        f"(409/422/403); got {r_mutate.status_code}"
    )

    # Step 3: form must remain accessible (submitted state, read-only view)
    r_form = label_client.get(f"/label/{valid_token}")
    assert r_form.status_code == 200, (
        "GET form must remain accessible after submit (read-only view)"
    )


def test_interrupted_session_resume_via_capability_link(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-16): same capability link resumes draft progress after interruption.

    If an SME closes their browser mid-labeling, re-opening the same signed link
    MUST restore draft progress so no work is lost (spec §8.5 resume semantics).
    """
    # Save draft progress (simulates partial labeling before browser close)
    r_save = label_client.patch(f"/label/{valid_token}", json=_DRAFT_INITIAL)
    assert r_save.status_code in (200, 204), (
        f"Draft save must succeed to enable interrupted-session resume; got {r_save.status_code}"
    )

    # Simulate session resume: fresh GET on the same signed link must succeed
    r_resume = label_client.get(f"/label/{valid_token}")
    assert r_resume.status_code == 200, (
        "Same capability link MUST serve the form again after interruption (resume via same link)"
    )
    # Form must expose saved draft state (not an empty/reset form)
    body = r_resume.text
    assert _DRAFT_ITEM_ID in body or _DRAFT_INITIAL["verdict"] in body, (
        "Resumed form must include saved draft state (not a blank form)"
    )


def test_kappa_not_computed_during_active_labeling(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-16): κ is batch-boundary-only; not live-computed during labeling.

    Spec §8.5 + R8: κ MUST only be computed at batch close. During active
    labeling the kappa endpoint MUST return kappa=null with an explanatory
    reason, not a live-computed float.
    """
    kappa_resp = label_client.get(f"/label/{valid_token}/kappa")
    assert kappa_resp.status_code == 200, (
        "GET /label/{token}/kappa must respond during active labeling; "
        f"got {kappa_resp.status_code}"
    )
    data = kappa_resp.json()
    assert data.get("kappa") is None, (
        "κ MUST be null during active labeling (batch-boundary-only, never live)"
    )
    assert data.get("reason") is not None, (
        "Response MUST include a reason explaining why κ is not yet computed"
    )


# ---------------------------------------------------------------------------
# M3-T09r — TC-M3-17: disagreement queue after batch close (R24)
# TC-M3-18: κ<0.6 → "needs rubric revision" action (R24)
# ---------------------------------------------------------------------------
#
# Scenarios (spec-delta.md §R24, spec §8.5 — 歧見審視):
#   1. Before batch close: queue unavailable (HTTP 409 batch-not-closed).
#   2. After batch close: κ-failing dimension listed first; dual labels
#      side-by-side with rubric anchors present.
#   3. Dimension with κ<0.6: "needs rubric revision" action surfaced.
#
# RED anchor: GET /label/{token}/disagreement absent until M3-T09.
# All three tests fail for the right reason (404, not import/syntax error).
# Imports from litmus.golden.kappa (kappa.py GREEN since M3-T04) succeed.
# ---------------------------------------------------------------------------

_GS_CLOSED = "gs-disagreement-01"
_SCOPE_CLOSED = f"task:{_GS_CLOSED}:{_ANNOTATOR_A}"

# Deterministic annotation fixture: coherence disagreement (κ=-1.0, < 0.6),
# fluency agreement (κ=1.0, passing).  TC-M3-17 ordering assertion and
# TC-M3-18 rubric-revision flag assertion both use this fixture.
_DISAGREE_ANNOTATIONS: list[tuple[str, str, str, str]] = [
    ("item-1", _ANNOTATOR_A, "coherence", "PASS"),
    ("item-1", _ANNOTATOR_B, "coherence", "FAIL"),
    ("item-2", _ANNOTATOR_A, "coherence", "PASS"),
    ("item-2", _ANNOTATOR_B, "coherence", "FAIL"),
    ("item-1", _ANNOTATOR_A, "fluency", "PASS"),
    ("item-1", _ANNOTATOR_B, "fluency", "PASS"),
    ("item-2", _ANNOTATOR_A, "fluency", "PASS"),
    ("item-2", _ANNOTATOR_B, "fluency", "PASS"),
]


@pytest.fixture()
def valid_token_closed(capability_secret: str) -> str:
    """Signed capability token for the closed-batch annotator-A scope, TTL 1h."""
    return sign(scope=_SCOPE_CLOSED, ttl=3600)


@pytest.fixture()
def closed_batch_label_client(pg_url: str, capability_secret: str) -> TestClient:
    """TestClient with a closed batch seeded in app.state for disagreement tests.

    The batch (gs-disagreement-01) is marked closed with two dimensions:
      - "coherence": full disagreement, κ=-1.0 (below 0.6 → rubric revision)
      - "fluency":   full agreement,   κ=1.0  (passing)

    During RED phase the disagreement route (M3-T09) is absent, so the
    seeded state is never queried; construction verifies the import tree is
    clean with no import/syntax errors.
    """
    from litmus.api.app import create_app
    from litmus.golden.kappa import Annotation, BatchAnnotations

    app = create_app(database_url=pg_url)
    annotations = [Annotation(iid, aid, dim, lbl) for iid, aid, dim, lbl in _DISAGREE_ANNOTATIONS]
    batch = BatchAnnotations(batch_id=_GS_CLOSED, closed=True, annotations=annotations)
    # M3-T09 build_queue() reads from this store or DB; fixture updated at GREEN.
    app.state.disagreement_batch = batch
    return TestClient(app)


def test_disagreement_queue_closed_before_batch_close(
    label_client: TestClient,
    valid_token: str,
) -> None:
    """R24 (TC-M3-17): disagreement queue unavailable before batch close.

    Spec §8.5 — 歧見審視:批次關閉後開放 (opens only after batch close).
    A fresh label_client has no batch-close event recorded; the disagreement
    endpoint must return HTTP 409 signalling the batch is not yet closed.

    RED: fails with 404 until M3-T09 implements the disagreement route.
    """
    response = label_client.get(f"/label/{valid_token}/disagreement")
    assert response.status_code == 409, (
        "Disagreement queue must return 409 when batch is not yet closed; "
        f"got {response.status_code}"
    )


def test_disagreement_queue_kappa_failing_dimension_first(
    closed_batch_label_client: TestClient,
    valid_token_closed: str,
) -> None:
    """R24 (TC-M3-17): κ-failing dimension listed first; dual labels + rubric anchors.

    Spec §8.5 — 歧見佇列 κ 未達維度優先; 逐題雙標並排+rubric 錨點.
    After batch close the queue orders dimensions by κ ascending (lowest first).
    Both annotators' labels appear side-by-side per item; rubric anchors present.

    Fixture: "coherence" κ=-1.0 (failing) must precede "fluency" κ=1.0 (passing).

    RED: fails with 404 until M3-T09 implements GET /label/{token}/disagreement.
    """
    response = closed_batch_label_client.get(f"/label/{valid_token_closed}/disagreement")
    assert response.status_code == 200, (
        f"Disagreement queue must return HTTP 200 after batch close; got {response.status_code}"
    )
    body = response.text
    pos_coherence = body.find("coherence")
    pos_fluency = body.find("fluency")
    assert pos_coherence != -1, (
        "κ-failing dimension 'coherence' must appear in the disagreement queue"
    )
    assert pos_fluency != -1, "Passing dimension 'fluency' must appear in the disagreement queue"
    assert pos_coherence < pos_fluency, (
        "κ-failing 'coherence' must appear before passing 'fluency' "
        "(κ-ascending order per spec §8.5)"
    )
    # Dual labels: annotator-b's FAIL must be visible alongside annotator-a's PASS
    assert "FAIL" in body, "Annotator-B FAIL label must appear in dual-annotator side-by-side view"
    assert "rubric" in body.lower(), "Rubric anchors must be present in the disagreement queue HTML"


def test_kappa_below_0_6_raises_rubric_revision_action(
    closed_batch_label_client: TestClient,
    valid_token_closed: str,
) -> None:
    """R24 (TC-M3-18): κ<0.6 dimension surfaces a 'needs rubric revision' action.

    Spec §8.5 — κ<0.6 → 標記需 rubric 修訂.  Any dimension whose κ falls below
    0.6 must be flagged with a 'needs rubric revision' marker so SMEs can
    identify rubric problems requiring review.

    Fixture: "coherence" has κ=-1.0 (< 0.6), triggering the rubric revision flag.

    RED: fails with 404 until M3-T09 implements GET /label/{token}/disagreement.
    """
    response = closed_batch_label_client.get(f"/label/{valid_token_closed}/disagreement")
    assert response.status_code == 200, (
        f"Disagreement queue must return HTTP 200 after batch close; got {response.status_code}"
    )
    body = response.text
    assert "revision" in body.lower(), (
        "κ<0.6 dimension must surface 'rubric revision' action in the "
        "disagreement queue (spec §8.5 — κ<0.6 → 標記需 rubric 修訂)"
    )
