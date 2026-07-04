"""Integration tests — SME label form: signed-capability access (M3-T07r, RED).

TC-M3-15 (R24, capability signature):
  - valid signed capability URL → HTTP 200 + <form> + rubric side-panel markup
  - tampered HMAC signature → 403, no form rendered
  - expired token (ttl=0) → 403, no form rendered
  - rendered view structurally omits co-annotator label fields (blind boundary)

TC-013 (R8, blind dispatch at HTTP boundary):
  - annotator A's HTTP response contains no annotator B identity or labels
    (structurally absent, not null — asserted at the HTTP layer)

RED anchor: importing from litmus.web.capability + litmus.web.label_form raises
  ModuleNotFoundError: No module named 'litmus.web'
until M3-T07 creates src/litmus/web/capability.py and src/litmus/web/label_form.py.
pytest will report a collection error for this entire module — all 5 tests RED.

Requirements: R24 (signed link, blind/dual server-controlled); R8 (blind).
Source: spec-delta.md §R24 §R8; design.md §"CLI command map" (dataset label --assign),
  §"Affected components" (web/ label form); m3-labelform-core.md §M3-T07r.
Author: test-engineer, M3-T07r, 2026-07-04.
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
from litmus.web.label_form import router as label_form_router  # noqa: F401  # RED anchor: litmus.web.label_form absent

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
