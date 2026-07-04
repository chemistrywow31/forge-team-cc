"""Baseline ledger router — M2-T02 (R19).

Public API
----------
compare_fingerprints(fp_a, fp_b, components_a, components_b) -> dict
    Return a cross-fingerprint refusal payload.  Single-sourced so that
    CLI (``litmus baseline verify``) and the HTTP endpoint share the same
    logic (R21 no defense gap).

_show_baseline_from_db(fingerprint, db) -> dict
    Look up a baseline ledger row by fingerprint (used by route + CLI).

_verify_baseline_from_db(fingerprint, db) -> dict
    Verify fingerprint against ledger; calls compare_fingerprints when the
    fingerprint is absent so the caller gets a structured refusal (R19).

HTTP routes (registered in app.py):
  GET /baseline/{fingerprint}         — show a baseline ledger entry
  GET /baseline/{fingerprint}/verify  — verify baseline integrity

Requirements: R19 (cross-fingerprint refusal; component_diff +
    suggested_action); R21 (CLI/Web same payload).
Source spec §5.4/§8.4/§8.6; design.md §API surface.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from litmus.db.models import Baseline as BaselineModel

# Keys whose change implies a fundamental runner reconfiguration — the run
# results cannot be compared without first rebuilding the baseline with the
# new configuration.
_REBUILD_KEYS: frozenset[str] = frozenset(
    {"model_id", "model_version", "params", "judge_fingerprint"}
)


def compare_fingerprints(
    fp_a: str,
    fp_b: str,
    components_a: Mapping[str, Any],
    components_b: Mapping[str, Any],
) -> dict[str, Any]:
    """Return a refusal payload when two fingerprints differ.

    Diffs *components_a* against *components_b* key by key.  The
    ``suggested_action`` is ``'rebuild-baseline'`` when any runner-config
    component changed (model_id, model_version, params, judge_fingerprint),
    or ``'open-ChangeSet'`` when only spec/dataset components changed
    (prompt, rubric_version, dataset_version).

    Args:
        fp_a: SHA-256 fingerprint of configuration A.
        fp_b: SHA-256 fingerprint of configuration B.
        components_a: The 7 §3 component mapping for configuration A.
        components_b: The 7 §3 component mapping for configuration B.

    Returns:
        ``{"component_diff": {key: (val_a, val_b), ...}, "suggested_action": ...}``
        where ``component_diff`` contains only the changed keys.

    Raises:
        ValueError: if ``fp_a == fp_b`` (identical fingerprints; nothing to diff).
    """
    if fp_a == fp_b:
        raise ValueError(
            f"Fingerprints are identical ({fp_a!r}); cross-fingerprint diff "
            "requires two distinct fingerprints."
        )

    all_keys = sorted(set(components_a) | set(components_b))
    diff: dict[str, tuple[Any, Any]] = {
        k: (components_a.get(k), components_b.get(k))
        for k in all_keys
        if components_a.get(k) != components_b.get(k)
    }

    action: str
    if any(k in _REBUILD_KEYS for k in diff):
        action = "rebuild-baseline"
    else:
        action = "open-ChangeSet"

    return {"component_diff": diff, "suggested_action": action}


# ---------------------------------------------------------------------------
# Pure implementation functions — called by routes and CLI alike (R21).
# ---------------------------------------------------------------------------


def _show_baseline_from_db(fingerprint: str, db: Session) -> dict[str, Any]:
    """Look up a baseline ledger entry by fingerprint (R19, R21).

    Args:
        fingerprint: SHA-256 baseline fingerprint to look up.
        db:          Active SQLAlchemy session.

    Returns:
        Baseline row data dict with ``found=True``, or ``{"found": False}``
        when the fingerprint is absent from the ledger.
    """
    row: BaselineModel | None = db.execute(
        select(BaselineModel).where(BaselineModel.fingerprint == fingerprint)
    ).scalar_one_or_none()
    if row is None:
        return {"fingerprint": fingerprint, "found": False}
    return {
        "fingerprint": row.fingerprint,
        "id": str(row.id),
        "standard_version_id": (
            str(row.standard_version_id) if row.standard_version_id is not None else None
        ),
        "target_config_id": (
            str(row.target_config_id) if row.target_config_id is not None else None
        ),
        "result_set_ref": row.result_set_ref,
        "found": True,
    }


def _verify_baseline_from_db(fingerprint: str, db: Session) -> dict[str, Any]:
    """Verify a fingerprint against the baseline ledger (R19, R21).

    If the fingerprint exists in the ledger: ``{"verified": True}``.
    If absent: compare against the latest ledger entry via
    ``compare_fingerprints`` and return a structured refusal payload.

    Args:
        fingerprint: SHA-256 fingerprint to verify.
        db:          Active SQLAlchemy session.

    Returns:
        ``{"fingerprint": fp, "verified": True}`` on match, or a refusal
        dict with ``"verified": False`` and ``component_diff`` /
        ``suggested_action`` fields when the fingerprint is not in the ledger.
    """
    row: BaselineModel | None = db.execute(
        select(BaselineModel).where(BaselineModel.fingerprint == fingerprint)
    ).scalar_one_or_none()
    if row is not None:
        return {"fingerprint": fingerprint, "verified": True}

    # Fingerprint absent — compare against the most recent ledger entry
    # so the caller can see what changed (R19 cross-fingerprint refusal).
    latest: BaselineModel | None = db.execute(
        select(BaselineModel).order_by(BaselineModel.id.desc())
    ).scalar_one_or_none()
    if latest is None:
        return {
            "fingerprint": fingerprint,
            "verified": False,
            "reason": "no baseline in ledger",
        }
    refusal = compare_fingerprints(
        latest.fingerprint,
        fingerprint,
        {"fingerprint": latest.fingerprint},
        {"fingerprint": fingerprint},
    )
    return {"fingerprint": fingerprint, "verified": False, **refusal}


# ---------------------------------------------------------------------------
# FastAPI router — baseline ledger read paths (R19/R21)
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/baseline", tags=["baseline"])


@router.get("/{fingerprint}")
def show_baseline(fingerprint: str) -> dict[str, Any]:
    """GET /baseline/{fingerprint} — show baseline ledger entry (R19, R21).

    Queries the baseline ledger for the given fingerprint and returns the
    stored row data.  Single-sourced with the CLI ``litmus baseline show``
    command (R21 no defense gap).

    Args:
        fingerprint: SHA-256 baseline fingerprint to look up.

    Returns:
        Baseline row data, or ``{"found": False}`` when absent.

    Raises:
        HTTPException(503): DB engine not yet initialised (startup guard).
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")
    with Session(_engine) as db:
        return _show_baseline_from_db(fingerprint, db)


@router.get("/{fingerprint}/verify")
def verify_baseline(fingerprint: str) -> dict[str, Any]:
    """GET /baseline/{fingerprint}/verify — verify baseline integrity (R19, R21).

    Checks whether the fingerprint is present in the append-only baseline
    ledger.  If absent, calls ``compare_fingerprints`` against the latest
    ledger entry to produce a structured cross-fingerprint refusal payload
    (R19).  Single-sourced with the CLI ``litmus baseline verify`` command
    (R21 no defense gap).

    Args:
        fingerprint: SHA-256 fingerprint to verify.

    Returns:
        ``{"verified": True}`` when found; refusal payload otherwise.

    Raises:
        HTTPException(503): DB engine not yet initialised (startup guard).
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")
    with Session(_engine) as db:
        return _verify_baseline_from_db(fingerprint, db)
