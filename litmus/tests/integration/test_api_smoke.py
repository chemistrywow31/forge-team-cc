"""API skeleton smoke tests (M1-T04, test-first=false).

Structural assertions only — no DB connection, no HTTP round-trips needed.
All checks use ``app.openapi()`` (in-process schema generation) and direct
module inspection so the test suite needs no ``httpx`` or running Postgres.

TC coverage: TC-005 parity (R21) is the behavioral oracle arriving in M1-T05r;
             these are *structural* gates for the scaffold.

M1-T04 | R21 | design.md §"API surface (§8.6 contract shapes)".
"""

from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_app() -> object:
    """Build the app with a no-op DB URL (engine created but never connected)."""
    from litmus.api.app import create_app

    return create_app(database_url="postgresql+psycopg://litmus:litmus@localhost:5432/litmus")


# ---------------------------------------------------------------------------
# Test 1 — create_app() is importable and returns a FastAPI instance
# ---------------------------------------------------------------------------


def test_app_importable() -> None:
    """create_app() must import and execute without raising."""
    from fastapi import FastAPI

    app = _make_app()
    assert isinstance(app, FastAPI), f"Expected FastAPI instance, got {type(app)}"


# ---------------------------------------------------------------------------
# Test 2 — POST /approvals is registered in the OpenAPI schema
# ---------------------------------------------------------------------------


def test_approvals_route_registered() -> None:
    """POST /approvals must appear in the OpenAPI paths (single-id only)."""
    from fastapi import FastAPI

    app = _make_app()
    assert isinstance(app, FastAPI)
    schema = app.openapi()
    paths: dict[str, object] = schema.get("paths", {})

    assert "/approvals" in paths, (
        f"POST /approvals not found in OpenAPI paths; registered paths: {list(paths)}"
    )
    route_methods = paths["/approvals"]
    assert isinstance(route_methods, dict)
    assert "post" in route_methods, (
        "POST method not registered for /approvals"
    )


# ---------------------------------------------------------------------------
# Test 3 — No /approvals/batch route (R5/TC-007 anchor)
# ---------------------------------------------------------------------------


def test_no_batch_approve_route() -> None:
    """OpenAPI schema MUST NOT contain any /approvals/batch route (R5, TC-007 anchor).

    The batch endpoint is explicitly forbidden in M1; its absence is an invariant
    guarded here so future implementers cannot accidentally add it before M2.
    """
    from fastapi import FastAPI

    app = _make_app()
    assert isinstance(app, FastAPI)
    schema = app.openapi()
    paths: dict[str, object] = schema.get("paths", {})

    batch_paths = [p for p in paths if "batch" in p.lower()]
    assert not batch_paths, (
        f"Batch approve route(s) MUST NOT exist in M1; found: {batch_paths}"
    )


# ---------------------------------------------------------------------------
# Test 4 — record_approval is importable and callable
# ---------------------------------------------------------------------------


def test_record_approval_importable() -> None:
    """record_approval must be importable from litmus.api.routers (S1 seam)."""
    from litmus.api.routers import record_approval

    assert callable(record_approval), "record_approval must be a callable"
