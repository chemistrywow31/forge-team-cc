"""Integration tests — audit tab + QA sampling action (M5-T06r, RED).

TC-R20-6 (R20, §8.3(5)): The audit tab lists system-sampled approvals (with
         per-item receipt + contact record), a computed zero-touch-approval-rate,
         and override-rate + zero-contact-approval weekly trends.
         A QA sampling action records a conclusion (pass/anomaly + note) to the
         hash chain; the chain stays verifiable after the append.
         QA cannot sample their own approval (§2.3 sampling separation).
         The audit tab deep-links to the litmus audit export.

Master row: TC-037 (R20).

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.services.audit_view'
(M5-T06 creates audit_view.py, audit_tab.html, and extends routers/audit.py
with GET /audit/tab + POST /audit/sampling; this file is the RED harness.)

Requirements: R20 (seven-element SHA-256 chain; QA sampling appends to chain),
              §8.3(5) (audit tab: system-sampled approvals w/ per-item receipt
              + contact record, override-rate + zero-contact-approval weekly
              trends, QA action = record conclusion pass/anomaly + note).
Source: spec-delta.md R20 §8.3(5); plan m5c-overview-audit.md M5-T06r.
Author: test-engineer, M5-T06r 2026-07-05.
Milestone: M5.
"""

from __future__ import annotations

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from litmus.audit.hashchain import append, genesis, verify  # M5-T01 — exists

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M5-T06 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.services.audit_view'
# ---------------------------------------------------------------------------
from litmus.api.services.audit_view import (  # noqa: F401  # RED anchor
    audit_tab_view,
    record_sampling,
)

# audit.py router — GET /audit/tab + POST /audit/sampling added by M5-T06.
from litmus.api.routers.audit import router as audit_router  # noqa: F401


# ---------------------------------------------------------------------------
# Minimal FastAPI app — only the audit router mounted for isolation.
# ---------------------------------------------------------------------------


def _make_audit_app() -> FastAPI:
    app = FastAPI()
    app.include_router(audit_router)
    return app


# ---------------------------------------------------------------------------
# In-memory chain fixture — seeded before each test that needs the chain.
#
# Records:
#   seq 0  — zero-touch approval (apv-001), approver=user-alpha
#   seq 1  — zero-touch approval (apv-002), approver=user-gamma
#   seq 2  — normal approval (apv-003) with receipt + contact record
#   seq 3  — sampling-audit entry (apv-001 reviewed by qa-epsilon)
# ---------------------------------------------------------------------------

_ZERO_TOUCH_APV_001: dict = {
    "event": "approval",
    "approval_id": "apv-001",
    "approver": "user-alpha",
    "producer": "user-beta",
    "zero_touch": True,
    "contact_record": None,
}
_ZERO_TOUCH_APV_002: dict = {
    "event": "approval",
    "approval_id": "apv-002",
    "approver": "user-gamma",
    "producer": "user-delta",
    "zero_touch": True,
    "contact_record": None,
}
_NORMAL_APV_003: dict = {
    "event": "approval",
    "approval_id": "apv-003",
    "approver": "user-alpha",
    "producer": "user-gamma",
    "zero_touch": False,
    "contact_record": "contact-c003",
}
_SAMPLING_ENTRY_001: dict = {
    "event": "sampling_audit",
    "approval_id": "apv-001",
    "reviewer": "qa-epsilon",
    "conclusion": "pass",
    "note": "Evidence reviewed; no anomaly found.",
    "receipt": "receipt-s001",
    "contact_record": "contact-c001",
}


def _build_seeded_chain() -> list[dict]:
    """Ephemeral 4-record chain: 2 zero-touch approvals + 1 normal + 1 sampling."""
    r0 = genesis(
        payload=_ZERO_TOUCH_APV_001,
        separation_of_duties=True,
        sampling_audit="none",
        action_envelope={"action": "approve", "version": "1"},
    )
    r1 = append(
        prev_record=r0,
        payload=_ZERO_TOUCH_APV_002,
        separation_of_duties=True,
        sampling_audit="none",
        action_envelope={"action": "approve", "version": "1"},
    )
    r2 = append(
        prev_record=r1,
        payload=_NORMAL_APV_003,
        separation_of_duties=True,
        sampling_audit="none",
        action_envelope={"action": "approve", "version": "1"},
    )
    r3 = append(
        prev_record=r2,
        payload=_SAMPLING_ENTRY_001,
        separation_of_duties=True,
        sampling_audit="sampled",
        action_envelope={"action": "sampling_audit", "version": "1"},
    )
    return [r0, r1, r2, r3]


# ---------------------------------------------------------------------------
# TC-R20-6 — audit tab GET route returns 200
# ---------------------------------------------------------------------------


def test_audit_tab_get_returns_200() -> None:
    """Given a GET /audit/tab request,
    When the route is registered (M5-T06),
    Then HTTP 200 is returned.

    TC-R20-6 | R20, §8.3(5) | audit tab route present | M5-T06r.
    In RED state returns 404/422/500 (route absent).
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    response = client.get("/audit/tab")
    assert response.status_code == 200, (
        f"GET /audit/tab must return 200; got {response.status_code} "
        "(route absent in RED state; M5-T06 adds it)"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — audit tab lists sampling-audit entries with per-item receipt +
#             contact record (§8.3(5) system-sampled approvals).
# ---------------------------------------------------------------------------


def test_audit_tab_lists_sampling_audit_entries() -> None:
    """Given a GET /audit/tab request with seeded sampling-audit entries,
    When the tab HTML is rendered,
    Then the page lists sampling-audit entries and each entry exposes
    a per-item receipt and a contact record (§8.3(5)).

    TC-R20-6 | R20, §8.3(5) | sampling entries w/ receipt + contact record | M5-T06r.
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    response = client.get("/audit/tab")
    assert response.status_code == 200, (
        f"GET /audit/tab must return 200; got {response.status_code}"
    )
    html = response.text
    # Sampling-audit section must be present.
    assert re.search(r'(?i)sampling.audit', html), (
        "Audit tab must list sampling-audit entries (§8.3(5) system-sampled approvals)"
    )
    # Per-item receipt reference must appear.
    assert re.search(r'(?i)\breceipt\b', html), (
        "Audit tab must show per-item receipt for sampled approvals (§8.3(5))"
    )
    # Per-item contact record must appear.
    assert re.search(r'(?i)contact.record', html), (
        "Audit tab must show per-item contact record for sampled approvals (§8.3(5))"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — audit tab shows zero-contact-approval rate (§8.3(5) weekly trend).
# ---------------------------------------------------------------------------


def test_audit_tab_shows_zero_contact_approval_rate() -> None:
    """Given a GET /audit/tab request,
    When the tab HTML is rendered,
    Then the page exposes a zero-contact-approval metric (rate or trend).

    TC-R20-6 | R20, §8.3(5) | zero-contact-approval weekly trend | M5-T06r.
    The fixture has 2 zero-touch approvals out of 3 total → 66.7% zero-touch rate.
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    response = client.get("/audit/tab")
    assert response.status_code == 200, (
        f"GET /audit/tab must return 200; got {response.status_code}"
    )
    html = response.text
    has_zero_contact_metric = (
        re.search(r'(?i)zero.contact', html) is not None
        or re.search(r'(?i)zero.touch', html) is not None
    )
    assert has_zero_contact_metric, (
        "Audit tab must surface a zero-contact-approval rate/trend "
        "(§8.3(5) weekly zero-contact-approval trend)"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — audit tab shows override-rate weekly trend (§8.3(5)).
# ---------------------------------------------------------------------------


def test_audit_tab_shows_override_rate_trend() -> None:
    """Given a GET /audit/tab request,
    When the tab HTML is rendered,
    Then the page exposes an override-rate metric or trend indicator.

    TC-R20-6 | R20, §8.3(5) | override-rate weekly trend | M5-T06r.
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    response = client.get("/audit/tab")
    assert response.status_code == 200, (
        f"GET /audit/tab must return 200; got {response.status_code}"
    )
    html = response.text
    assert re.search(r'(?i)override.rate', html), (
        "Audit tab must surface an override-rate weekly trend "
        "(§8.3(5) override-rate trend required alongside zero-contact-approval trend)"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — audit tab deep-links to litmus audit export (§8.3(5)).
# ---------------------------------------------------------------------------


def test_audit_tab_deep_links_to_export() -> None:
    """Given a GET /audit/tab request,
    When the tab HTML is rendered,
    Then a hyperlink to the audit export (/audit/export) is present.

    TC-R20-6 | R20, §8.3(5) | deep-link to litmus audit export | M5-T06r.
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    response = client.get("/audit/tab")
    assert response.status_code == 200, (
        f"GET /audit/tab must return 200; got {response.status_code}"
    )
    assert "/audit/export" in response.text, (
        "Audit tab must include a deep-link to /audit/export so a reviewer "
        "can download the standalone-verifiable chain bundle (§8.3(5) / R20 DoD 5)"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — audit_tab_view() returns structured data with sampling entries
#             and zero-touch-approval-rate.
# ---------------------------------------------------------------------------


def test_audit_tab_view_returns_sampling_entries_and_rate() -> None:
    """Given a seeded chain with sampling-audit entries and zero-touch approvals,
    When audit_tab_view(records) is called,
    Then the result contains sampling_audit_entries and zero_touch_approval_rate.

    TC-R20-6 | R20, §8.3(5) | audit_tab_view structured response | M5-T06r.
    """
    chain = _build_seeded_chain()
    result = audit_tab_view(chain)
    assert "sampling_audit_entries" in result, (
        "audit_tab_view() must return a 'sampling_audit_entries' key "
        "(§8.3(5) system-sampled approvals list)"
    )
    assert "zero_touch_approval_rate" in result, (
        "audit_tab_view() must return a 'zero_touch_approval_rate' key "
        "(§8.3(5) zero-contact-approval rate)"
    )
    entries = result["sampling_audit_entries"]
    assert len(entries) >= 1, (
        f"audit_tab_view() must include at least 1 sampling-audit entry; got {entries!r}"
    )
    rate = result["zero_touch_approval_rate"]
    # 2 zero-touch out of 3 approvals = 2/3 ≈ 0.667
    assert 0.0 <= rate <= 1.0, (
        f"zero_touch_approval_rate must be in [0, 1]; got {rate!r}"
    )
    assert rate > 0.0, (
        "zero_touch_approval_rate must be > 0 with 2 zero-touch approvals in fixture; "
        f"got {rate!r}"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — QA sampling action appends a record to the chain, chain verifies.
# ---------------------------------------------------------------------------


def test_qa_sampling_action_appends_record_to_chain() -> None:
    """Given a seeded chain,
    When record_sampling(approval_id, reviewer, conclusion, note) is called,
    Then a new audit record is returned that can be appended to the chain.

    TC-R20-6 | R20 | QA sampling action appends to hash chain | M5-T06r.
    """
    chain = _build_seeded_chain()
    prev_len = len(chain)
    new_record = record_sampling(
        chain=chain,
        approval_id="apv-002",
        reviewer="qa-epsilon",
        conclusion="anomaly",
        note="Reviewer contact missing from approval record.",
    )
    assert new_record is not None, (
        "record_sampling() must return a new audit record (dict); got None"
    )
    assert new_record.get("seq") == prev_len, (
        f"New record seq must be {prev_len} (next in chain); got {new_record.get('seq')!r}"
    )


def test_chain_verifies_clean_after_qa_sampling() -> None:
    """Given a seeded chain extended with a QA sampling record,
    When verify() is called on the extended chain,
    Then ok=True and no tamper is detected.

    TC-R20-6 | R20 'append-only SHA-256 chain; independently verifiable' | M5-T06r.
    """
    chain = _build_seeded_chain()
    new_record = record_sampling(
        chain=chain,
        approval_id="apv-002",
        reviewer="qa-epsilon",
        conclusion="pass",
        note="Evidence confirmed complete.",
    )
    extended_chain = chain + [new_record]
    ok, first_bad = verify(extended_chain)
    assert ok is True, (
        f"Chain must verify clean after QA sampling append; "
        f"got ok={ok}, first_bad_seq={first_bad}"
    )
    assert first_bad is None, (
        f"No tamper expected; first_bad_seq must be None; got {first_bad!r}"
    )


# ---------------------------------------------------------------------------
# TC-R20-6 — QA cannot sample their own approval (§2.3 sampling separation).
# ---------------------------------------------------------------------------


def test_qa_cannot_sample_own_approval() -> None:
    """Given a seeded chain where apv-001 was approved by user-alpha,
    When record_sampling is called with reviewer=user-alpha on apv-001,
    Then a SamplingSeparationError (or equivalent ValueError) is raised —
    QA may not review their own approval (§2.3 sampling separation).

    TC-R20-6 | R20, §2.3 | self-sampling refused | M5-T06r.
    """
    chain = _build_seeded_chain()
    # user-alpha is the approver of apv-001 (seq 0 in the chain)
    with pytest.raises((ValueError, Exception), match=r'(?i)(self|own|separat|reviewer)'):
        record_sampling(
            chain=chain,
            approval_id="apv-001",
            reviewer="user-alpha",   # approver of apv-001 — must be refused
            conclusion="pass",
            note="Should be refused by §2.3 guard.",
        )


# ---------------------------------------------------------------------------
# TC-R20-6 — POST /audit/sampling API: records conclusion to chain.
# ---------------------------------------------------------------------------


def test_post_audit_sampling_returns_201() -> None:
    """Given a POST /audit/sampling request with a valid approval_id and reviewer,
    When the route is registered (M5-T06),
    Then HTTP 201 (or 200) is returned and the response confirms the append.

    TC-R20-6 | R20, §8.3(5) | POST /audit/sampling records conclusion | M5-T06r.
    In RED state returns 404/422 (route absent).
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    payload = {
        "approval_id": "apv-002",
        "reviewer": "qa-epsilon",
        "conclusion": "pass",
        "note": "Checked: evidence complete.",
    }
    response = client.post("/audit/sampling", json=payload)
    assert response.status_code in (200, 201), (
        f"POST /audit/sampling must return 200 or 201; got {response.status_code} "
        "(route absent in RED state; M5-T06 adds it)"
    )


def test_post_audit_sampling_self_review_refused() -> None:
    """Given a POST /audit/sampling where reviewer matches the approver of approval_id,
    When the route processes the request,
    Then HTTP 409 or 422 is returned — self-sampling is refused (§2.3).

    TC-R20-6 | R20, §2.3 | POST /audit/sampling self-review API refusal | M5-T06r.
    In RED state returns 404 (route absent).
    """
    client = TestClient(_make_audit_app(), raise_server_exceptions=True)
    payload = {
        "approval_id": "apv-001",
        "reviewer": "user-alpha",  # approver of apv-001 — self-sampling
        "conclusion": "pass",
        "note": "Must be refused.",
    }
    response = client.post("/audit/sampling", json=payload)
    assert response.status_code in (409, 422), (
        f"POST /audit/sampling with self-reviewing approver must return 409 or 422; "
        f"got {response.status_code} (§2.3 sampling separation)"
    )
