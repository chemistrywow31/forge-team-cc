"""Audit router: GET /audit/export (R20, R21).

Produces the same JSON bundle payload as ``litmus audit export --range`` (CLI),
satisfying the R21 no-CLI/Web-defense-gap constraint.  Both surfaces consume the
single-source ``build_export_bundle()`` payload from ``litmus.audit.export``.

M5 implementation: returns a bundle built from an empty record set (no DB-backed
range query yet).  Full range query wires in the M6 milestone once audit_record
rows are populated at governance events.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from litmus.audit.export import build_export_bundle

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
