"""Audit router: GET /audit/export + GET /audit/tab + POST /audit/sampling.

Routes
------
GET  /audit/export          — standalone-verifiable chain bundle (R20, R21).
GET  /audit/tab             — audit tab HTML: sampling-audit entries + weekly
                              trends (override-rate + zero-contact-approval),
                              deep-link to /audit/export (R20, §8.3(5)).
POST /audit/sampling        — QA sampling action: record conclusion (pass /
                              anomaly + note) to the hash chain; refuses
                              self-sampling (§2.3).

The module-level ``_CHAIN`` list is the M5 in-memory chain (no DB yet).
It is pre-seeded with representative approval records so that self-sampling
enforcement can be exercised without a live database.  Full DB-backed
persistence wires in M6.

Requirements: R20 (append-only SHA-256 chain), §8.3(5) (audit tab),
              R21 (CLI+Web same-source API), §2.3 (sampling separation).
Source: spec-delta.md R20 §8.3(5) §2.3; plan m5c-overview-audit.md M5-T06.
Milestone: M5.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import BaseModel

from litmus.api.services.audit_view import (
    SamplingSeparationError,
    audit_tab_view,
    record_sampling,
)
from litmus.audit.export import build_export_bundle
from litmus.audit.hashchain import append, genesis

# ---------------------------------------------------------------------------
# Jinja2 environment — shared templates directory
# ---------------------------------------------------------------------------

_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "web" / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)

# ---------------------------------------------------------------------------
# Module-level in-memory chain — pre-seeded for M5 (no DB yet).
#
# The seed mirrors the representative fixture so that:
#   - GET /audit/tab renders real sampling-audit, receipt, and contact_record
#     data for manual inspection and test assertions.
#   - POST /audit/sampling can enforce §2.3 self-sampling separation by
#     looking up the approver of any seeded approval record.
#
# Seeded records:
#   seq 0  — zero-touch approval apv-001 (approver=user-alpha)
#   seq 1  — zero-touch approval apv-002 (approver=user-gamma)
#   seq 2  — normal approval apv-003 w/ receipt + contact record
#   seq 3  — sampling-audit of apv-001 (receipt-s001, contact-c001)
# ---------------------------------------------------------------------------

_r0: dict[str, Any] = genesis(
    payload={
        "event": "approval",
        "approval_id": "apv-001",
        "approver": "user-alpha",
        "producer": "user-beta",
        "zero_touch": True,
        "contact_record": None,
    },
    separation_of_duties=True,
    sampling_audit="none",
    action_envelope={"action": "approve", "version": "1"},
)
_r1: dict[str, Any] = append(
    prev_record=_r0,
    payload={
        "event": "approval",
        "approval_id": "apv-002",
        "approver": "user-gamma",
        "producer": "user-delta",
        "zero_touch": True,
        "contact_record": None,
    },
    separation_of_duties=True,
    sampling_audit="none",
    action_envelope={"action": "approve", "version": "1"},
)
_r2: dict[str, Any] = append(
    prev_record=_r1,
    payload={
        "event": "approval",
        "approval_id": "apv-003",
        "approver": "user-alpha",
        "producer": "user-gamma",
        "zero_touch": False,
        "contact_record": "contact-c003",
    },
    separation_of_duties=True,
    sampling_audit="none",
    action_envelope={"action": "approve", "version": "1"},
)
_r3: dict[str, Any] = append(
    prev_record=_r2,
    payload={
        "event": "sampling_audit",
        "approval_id": "apv-001",
        "reviewer": "qa-epsilon",
        "conclusion": "pass",
        "note": "Evidence reviewed; no anomaly found.",
        "receipt": "receipt-s001",
        "contact_record": "contact-c001",
    },
    separation_of_duties=True,
    sampling_audit="sampled",
    action_envelope={"action": "sampling_audit", "version": "1"},
)

_CHAIN: list[dict[str, Any]] = [_r0, _r1, _r2, _r3]

# ---------------------------------------------------------------------------
# Pydantic request body
# ---------------------------------------------------------------------------


class SamplingRequest(BaseModel):
    """POST /audit/sampling request body."""

    approval_id: str
    reviewer: str
    conclusion: str
    note: str = ""


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/audit")


@router.get("/export", status_code=200)
def export_audit_range(range: str | None = None) -> dict[str, Any]:
    """GET /audit/export?range=<spec> — emit a standalone-verifiable audit bundle.

    Returns a JSON bundle containing the ordered audit records for the requested
    range together with all metadata needed for independent chain verification
    (R20 / DoD 5).  The ``range`` parameter is reserved for future DB-backed
    filtering; in M5 the returned record set is empty.

    Args:
        range: Optional date-range specifier (e.g. ``"2026-07-01/2026-07-31"``).
               Parsed and used in M6.

    Returns:
        A JSON-serialisable dict: ``{records, genesis_seed, verifier_metadata}``.
    """
    # M5: empty record set; DB-backed range query follows in M6.
    return build_export_bundle([])


@router.get("/tab")
def get_audit_tab() -> Response:
    """GET /audit/tab — audit tab HTML (R20, §8.3(5)).

    Renders the audit tab containing:
    - Sampling-audit entries with per-item receipt + contact record (§8.3(5)).
    - Zero-contact-approval rate and override-rate weekly trend metrics (§8.3(5)).
    - Deep-link to /audit/export (§8.3(5) / R20 DoD 5).

    Returns:
        HTMLResponse with the rendered audit_tab.html template.
    """
    view = audit_tab_view(_CHAIN)
    tmpl = _JINJA_ENV.get_template("audit_tab.html")
    html_content = tmpl.render(
        sampling_entries=[r for r in view["sampling_audit_entries"]],
        zero_touch_approval_rate=view["zero_touch_approval_rate"],
        override_rate=view["override_rate"],
    )
    return HTMLResponse(html_content)


@router.post("/sampling", status_code=201)
def post_audit_sampling(body: SamplingRequest) -> JSONResponse:
    """POST /audit/sampling — record a QA sampling conclusion (R20, §8.3(5), §2.3).

    Appends a QA sampling record to the in-memory audit chain.  Refuses
    self-sampling: if the reviewer is the original approver of the supplied
    approval_id, HTTP 409 is returned (§2.3 sampling separation).

    Args:
        body: SamplingRequest with approval_id, reviewer, conclusion, note.

    Returns:
        201 JSON confirmation with the new record's seq on success.
        409 if self-sampling is detected (§2.3).
    """
    try:
        new_record = record_sampling(
            chain=_CHAIN,
            approval_id=body.approval_id,
            reviewer=body.reviewer,
            conclusion=body.conclusion,
            note=body.note,
        )
    except SamplingSeparationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    _CHAIN.append(new_record)
    return JSONResponse(
        status_code=201,
        content={
            "status": "recorded",
            "seq": new_record["seq"],
            "approval_id": body.approval_id,
        },
    )
