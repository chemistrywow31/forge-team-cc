"""Integration tests: ChangeSet approve endpoint receipt guard — M4-T05r.

TC-M4-03c (R3, DoD 2): non_negotiable failed ChangeSet has no approve path —
    POST /changesets/{id}/approve is rejected when ChangeSet.state == 'failed'.
TC-M4-05a (R5, §4.2, §8.3): evidence-receipt guard on the ChangeSet approve endpoint:
    - version_token + receipts[] (blocker-grade) + attestation required;
      422 names the missing item.
    - actor+time conflict → 409 {actor, time}.
    - No batch endpoint: single changeset id per call (URL path, not body list).
    - Both passed→approved and degraded→approved transitions enforce the guard.
TC-M4-06 (R6, §8.3): fingerprint change voids receipts + aborts in-flight approval
    mid-changeset — POST /changesets/{id}/approve rejects a voided receipt.

RED state — all API tests fail with HTTP 404:
    POST /changesets/{changeset_id}/approve does not exist yet.
    M4-T05 will create the endpoint and make these tests GREEN.

Requirements:
    R3 (DoD 2) — no approve/override path for non_negotiable terminal 'failed'.
    R5 (§8.3) — version_token + receipts[] + attestation; 422 naming missing item;
                 409 conflict; no batch-approve route for changesets.
    R6 (§8.3) — fingerprint change → receipt void + in-flight approval dismissed.
Source: spec-delta.md §R3, §R5, §R6; plan m4c-approve-gate.md M4-T05r.
Milestone: M4c.
"""

from __future__ import annotations

import os
import re
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from litmus.db.models import Approval, Changeset, EvidenceReceipt  # noqa: F401

_LITMUS_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head once per module; return the connection URL."""
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=_LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed (migration infrastructure absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture(scope="module")
def client(migrated_db_url: str) -> TestClient:
    """Module-scoped TestClient for the full Litmus app."""
    from litmus.api.app import create_app

    return TestClient(
        create_app(database_url=migrated_db_url),
        raise_server_exceptions=True,
    )


@pytest.fixture()
def db_session(migrated_db_url: str) -> Session:
    """Per-test session; transaction rolled back on teardown."""
    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        yield session
        session.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------
# Helpers — committed fixtures visible to the TestClient
# ---------------------------------------------------------------------------


def _commit_changeset(db_url: str, state: str) -> uuid.UUID:
    """Insert and commit a Changeset row; returns its UUID."""
    engine = create_engine(db_url)
    cs_id = uuid.uuid4()
    with Session(engine) as session:
        session.add(Changeset(id=cs_id, state=state, diff={"diff_kind": "prompt"}))
        session.commit()
    engine.dispose()
    return cs_id


def _commit_receipt_and_approval(
    db_url: str,
    changeset_id: uuid.UUID,
    fingerprint: str,
) -> tuple[str, uuid.UUID]:
    """Issue and commit a receipt + pending Approval; returns (receipt_hash, approval_id)."""
    from litmus.api.routers.receipts import issue_receipt

    engine = create_engine(db_url)
    with Session(engine) as session:
        receipt_hash = issue_receipt(
            session,
            changeset_id=changeset_id,
            viewer="reviewer",
            fingerprint=fingerprint,
        )
        approval_id = uuid.uuid4()
        session.add(
            Approval(
                id=approval_id,
                subject_id=changeset_id,
                approved_by="reviewer",
                produced_by="author",
                evidence_hash=receipt_hash,
                attestation="in-flight approval",
                created_at=datetime.now(tz=UTC),
                status="pending",
            )
        )
        session.commit()
    engine.dispose()
    return receipt_hash, approval_id


# ---------------------------------------------------------------------------
# TC-M4-03c — failed ChangeSet → no approve control (R3, DoD 2)
# ---------------------------------------------------------------------------


def test_failed_changeset_has_no_approve_control(client: TestClient, migrated_db_url: str) -> None:
    """TC-M4-03c | R3 | DoD 2
    Given a ChangeSet in state 'failed' (non_negotiable regression — terminal),
    When an actor calls POST /changesets/{id}/approve with valid receipt + token,
    Then the endpoint rejects the approve attempt — no approve path exists.

    spec-delta §R3: 'no transition, endpoint, or UI control that reaches approved'.
    RED: returns 404 (endpoint not yet created); GREEN must return 422 (state guard).
    """
    failed_id = _commit_changeset(migrated_db_url, "failed")

    response = client.post(
        f"/changesets/{failed_id}/approve",
        json={
            "version_token": "vt-m4-03c",
            "receipts": ["receipt-hash-m4-03c"],
            "attestation": "attempt to approve a non-negotiable-failed changeset",
        },
    )
    # Approve path must not succeed — any 2xx is a spec violation.
    assert response.status_code == 422, (
        "POST /changesets/{id}/approve on a 'failed' ChangeSet MUST return 422 "
        "(no approve path for non_negotiable terminal state — R3 DoD 2); "
        f"got HTTP {response.status_code} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert any(k in detail_str for k in ("failed", "terminal", "state", "no approve")), (
        f"422 body must mention the invalid state or terminal guard; got: {response.json()!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-05a — receipt guard on changeset approve (R5, §4.2, §8.3)
# ---------------------------------------------------------------------------


def test_changeset_approve_missing_receipt_returns_422(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §8.3
    Given a passed ChangeSet, When POST /changesets/{id}/approve is called with
    receipts=[] (no blocker-grade evidence receipt),
    Then the API returns 422 naming 'receipt' as the missing item.

    RED: returns 404 (endpoint not yet created); GREEN must return 422.
    """
    cs_id = _commit_changeset(migrated_db_url, "passed")

    response = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-missing-receipt",
            "receipts": [],  # missing — required (R5)
            "attestation": "I attest",
        },
    )
    assert response.status_code == 422, (
        "Missing receipts[] must return 422 naming 'receipt' (R5 §8.3); "
        f"got HTTP {response.status_code}: {response.text} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert "receipt" in detail_str, (
        f"422 body must name 'receipt' as the missing item (§8.3); got {response.json()!r}"
    )


def test_changeset_approve_missing_version_token_returns_422(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §8.3
    Given a passed ChangeSet, When POST /changesets/{id}/approve is called with
    version_token='' (blank),
    Then the API returns 422 naming 'version_token' as the missing item.

    RED: returns 404; GREEN must return 422.
    """
    cs_id = _commit_changeset(migrated_db_url, "passed")

    response = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "",  # blank — required (§8.3)
            "receipts": ["receipt-hash-placeholder"],
            "attestation": "I attest",
        },
    )
    assert response.status_code == 422, (
        "Blank version_token must return 422 naming 'version_token' (R5 §8.3); "
        f"got HTTP {response.status_code}: {response.text} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert "version_token" in detail_str, (
        f"422 body must name 'version_token' as the missing item (§8.3); got {response.json()!r}"
    )


def test_changeset_approve_missing_attestation_returns_422(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §8.3
    Given a passed ChangeSet, When POST /changesets/{id}/approve is called with
    attestation='' (blank),
    Then the API returns 422 naming 'attestation' as the missing item.

    RED: returns 404; GREEN must return 422.
    """
    cs_id = _commit_changeset(migrated_db_url, "passed")

    response = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-missing-attestation",
            "receipts": ["receipt-hash-placeholder"],
            "attestation": "",  # blank — required (§8.3)
        },
    )
    assert response.status_code == 422, (
        "Blank attestation must return 422 naming 'attestation' (R5 §8.3); "
        f"got HTTP {response.status_code}: {response.text} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert "attestation" in detail_str, (
        f"422 body must name 'attestation' as the missing item (§8.3); got {response.json()!r}"
    )


def test_changeset_approve_stale_token_returns_409(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §8.3 | 409 conflict
    Given a passed ChangeSet that has already been approved once,
    When the same changeset is approved a second time with the same (stale) token,
    Then the API returns 409 with {actor, time} in the body.

    RED: first approve returns 404 (endpoint not yet created); assertion fails there.
    GREEN: first returns 200, second returns 409 {actor, time}.
    """
    cs_id = _commit_changeset(migrated_db_url, "passed")
    receipt_hash, _ = _commit_receipt_and_approval(
        migrated_db_url, cs_id, fingerprint="fp-409-test"
    )

    # Approve once — must succeed (200/201) before we can produce a conflict
    first = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-v1",
            "receipts": [receipt_hash],
            "attestation": "First valid approval",
        },
    )
    assert first.status_code in (200, 201), (
        "First approve must succeed (2xx) to set up 409 conflict scenario; "
        f"got HTTP {first.status_code}: {first.text} "
        "[RED: endpoint not yet created → 404]"
    )

    # Second call with same (stale) token → 409 conflict {actor, time}
    second = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-v1",  # same (stale) token
            "receipts": [receipt_hash],
            "attestation": "Conflicting second approval attempt",
        },
    )
    assert second.status_code == 409, (
        "Second approve (stale token) must return 409 {actor, time} (§8.3); "
        f"got HTTP {second.status_code}: {second.text}"
    )
    detail = second.json()
    assert isinstance(detail, dict), f"409 body must be a dict; got {detail!r}"
    assert "actor" in detail, f"409 body must contain 'actor'; got keys: {sorted(detail)}"
    assert "time" in detail, f"409 body must contain 'time'; got keys: {sorted(detail)}"


def _collect_api_routes(routes: list) -> list:
    """Flatten all APIRoute objects from a FastAPI route list.

    FastAPI 0.139+ wraps included routers in ``_IncludedRouter``; the actual
    ``APIRoute`` objects live inside ``_IncludedRouter.original_router.routes``.
    This helper recurses until all leaf ``APIRoute`` instances are collected.
    """
    from fastapi.routing import APIRoute

    result: list[APIRoute] = []
    for route in routes:
        if isinstance(route, APIRoute):
            result.append(route)
        elif hasattr(route, "original_router"):
            # _IncludedRouter wraps an APIRouter — recurse into its routes
            result.extend(_collect_api_routes(route.original_router.routes))
    return result


def test_no_batch_changeset_approve_route_single_id_only(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §8.3 | structural no-batch
    Given the full API route surface,
    When enumerated,
    Then (a) no route accepts multiple changeset ids per approve call (no batch),
    And  (b) exactly one POST /changesets/{id}/approve route exists (single-id).

    No batch-approve endpoint MAY exist (spec §R5, §8.3, §8.6).
    Uses recursive walk via _IncludedRouter.original_router (FastAPI 0.139+).
    """
    from litmus.api.app import create_app

    app = create_app(database_url=migrated_db_url)
    all_routes = _collect_api_routes(app.routes)

    # (a) No batch/bulk/multi changeset approve route
    batch_re = re.compile(r"/(changesets?).*(batch|bulk|multi)", re.IGNORECASE)
    batch_routes = [r.path for r in all_routes if batch_re.search(r.path)]
    assert not batch_routes, (
        f"Batch changeset-approve route MUST NOT exist (R5 §8.3); found: {batch_routes}"
    )

    # (b) Single-id approve route must exist: POST /changesets/{id}/approve
    single_approve_re = re.compile(r"^/changesets/\{[^}]+\}/approve$", re.IGNORECASE)
    single_approve_routes = [
        r.path for r in all_routes if single_approve_re.search(r.path) and "POST" in r.methods
    ]
    assert len(single_approve_routes) == 1, (
        "Exactly one POST /changesets/{id}/approve route must exist (R5 single-id); "
        f"found: {single_approve_routes}"
    )


def test_degraded_changeset_approve_also_enforces_receipt_guard(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-05a | R5 | §4.2 — degraded→approved path also enforces receipt guard
    Given a ChangeSet in state 'degraded' (general-dimension regression only),
    When POST /changesets/{id}/approve is called with receipts=[] (missing),
    Then the API returns 422 naming 'receipt' (guard fires before state check).

    Confirms that both §4.2 transitions (passed→approved, degraded→approved)
    enforce the evidence-receipt guard (dispatch: 'both §4.2 approved-transitions').
    RED: returns 404; GREEN must return 422.
    """
    cs_id = _commit_changeset(migrated_db_url, "degraded")

    response = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-degraded-missing-receipt",
            "receipts": [],  # missing — required (R5)
            "attestation": "I attest",
        },
    )
    assert response.status_code == 422, (
        "Receipt guard must fire on degraded→approved path too (R5 §4.2); "
        f"got HTTP {response.status_code}: {response.text} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert "receipt" in detail_str, (
        f"422 body must name 'receipt' (guard on degraded path); got {response.json()!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-06 — fingerprint change voids receipt + aborts in-flight approval (R6)
# ---------------------------------------------------------------------------


def test_fingerprint_change_voids_receipt_and_aborts_in_flight_approval(
    client: TestClient, migrated_db_url: str
) -> None:
    """TC-M4-06 | R6 | §8.3
    Given a passed ChangeSet with a pending approval holding receipt r (fingerprint f),
    When the fingerprint changes from f to f' (void_on_fingerprint_change called),
    Then:
      (a) r is voided (voided_at is set),
      (b) the pending approval is dismissed,
      (c) POST /changesets/{id}/approve with the now-voided receipt r returns 422
          (fresh receipt required for f' — approval aborted mid-changeset).

    spec-delta §R6: 'r is voided, the pending approval is dismissed, and a fresh
    receipt is required'.
    RED: (c) returns 404 (endpoint not yet created); GREEN must return 422.
    """
    from litmus.runner.receipts import void_on_fingerprint_change

    cs_id = _commit_changeset(migrated_db_url, "passed")
    fingerprint_f = "fp-original-m4-06"
    fingerprint_f_prime = "fp-changed-m4-06"

    receipt_hash, approval_id = _commit_receipt_and_approval(
        migrated_db_url, cs_id, fingerprint=fingerprint_f
    )

    # Void the receipt + dismiss the pending approval (fingerprint change event)
    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        void_on_fingerprint_change(session, cs_id, fingerprint_f_prime)
        session.commit()

        # (a) receipt is voided
        from sqlalchemy import select

        receipt_row = session.execute(
            select(EvidenceReceipt).where(EvidenceReceipt.receipt_hash == receipt_hash)
        ).scalar_one_or_none()
        assert receipt_row is not None, "Pre-condition: EvidenceReceipt row must exist"
        assert receipt_row.voided_at is not None, (
            "Receipt r must be voided (voided_at set) on fingerprint change "
            "(R6 §8.3); voided_at is None"
        )

        # (b) pending approval is dismissed
        approval_row = session.execute(
            select(Approval).where(Approval.id == approval_id)
        ).scalar_one_or_none()
        assert approval_row is not None, "Pre-condition: Approval row must exist"
        assert approval_row.status == "dismissed", (
            "Pending approval must be dismissed on fingerprint change (R6); "
            f"got status={approval_row.status!r}"
        )
    engine.dispose()

    # (c) POST /changesets/{id}/approve with voided receipt → 422 (fresh receipt needed)
    response = client.post(
        f"/changesets/{cs_id}/approve",
        json={
            "version_token": "vt-stale-m4-06",
            "receipts": [receipt_hash],  # voided receipt for old fingerprint f
            "attestation": "Attempt to approve with stale/voided receipt",
        },
    )
    assert response.status_code == 422, (
        "Voided receipt must be rejected with 422 (fresh receipt required for "
        f"{fingerprint_f_prime!r}); got HTTP {response.status_code}: {response.text} "
        "[RED: endpoint not yet created → 404]"
    )
    detail_str = str(response.json()).lower()
    assert any(k in detail_str for k in ("void", "receipt", "stale", "invalid", "fresh")), (
        f"422 body must mention voided/stale/invalid receipt; got {response.json()!r}"
    )
