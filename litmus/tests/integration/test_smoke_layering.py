"""Integration tests: layered smoke gate — smoke before full + cost surfaced (M4-T07r).

TC-M4-16a (R16): Given a small diff, When regression starts, Then the smoke slice runs
                  first and the full run starts only after smoke passes; smoke fail → no full.
TC-M4-16b (R16): Given any Run report/progress, When it is viewed, Then cost_so_far is present.

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.runner.scheduler'
(M4-T07 creates src/litmus/runner/scheduler.py; this file is the RED harness.)

Requirements: R16 (§10, §5.2 layered triggering + cost always visible on report).
Source: spec-delta.md §R16; design.md §"API surface" progress payload (GET /runs/{id}/progress).
Plan: m4d-canary-smoke.md M4-T07r.
Milestone: M4d.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T07 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.runner.scheduler'
# ---------------------------------------------------------------------------
from litmus.runner.scheduler import plan_regression  # RED anchor  # noqa: F401

import os
import subprocess
import uuid
from decimal import Decimal
from pathlib import Path

import pytest

_LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head and return the connection URL."""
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
            "alembic upgrade head failed:\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


# ---------------------------------------------------------------------------
# TC-M4-16a — smoke slice dispatched before full (R16)
# ---------------------------------------------------------------------------


def test_small_diff_smoke_slice_dispatched_first() -> None:
    """Given a small diff,
    When plan_regression is called with that diff,
    Then the first job in the returned plan is a smoke_slice and the
    second job is a full regression gated on the smoke result.

    TC-M4-16a | R16 | spec-delta §R16 + §10 layered triggering | M4-T07r.
    R16 MUST: 'run a smoke slice first for small diffs and proceed to
    full regression only on smoke pass'.
    """
    diff = {
        "diff_kind": "prompt",
        "size": "small",
        "diff_payload": {"old": "You are a judge.", "new": "You are a strict judge."},
    }
    jobs = plan_regression(diff)
    assert len(jobs) >= 2, (
        f"Small diff must produce at least 2 jobs (smoke_slice + full); got {len(jobs)}"
    )
    kinds = [j.kind for j in jobs]
    assert kinds[0] == "smoke_slice", (
        f"First job must be 'smoke_slice' (R16 layered triggering); got {kinds[0]!r}"
    )
    assert kinds[1] == "full", (
        f"Second job must be 'full'; got {kinds[1]!r}"
    )


def test_full_regression_requires_smoke_pass() -> None:
    """Given a small diff plan,
    When plan_regression returns jobs,
    Then the full job has requires='smoke_slice' (gated — must not start until smoke passes).

    TC-M4-16a | R16 | spec-delta §R16 smoke gate contract | M4-T07r.
    """
    diff = {
        "diff_kind": "prompt",
        "size": "small",
        "diff_payload": {"new": "strict"},
    }
    jobs = plan_regression(diff)
    full_job = next((j for j in jobs if j.kind == "full"), None)
    assert full_job is not None, "plan_regression must include a 'full' job for small diffs"
    assert full_job.requires == "smoke_slice", (
        "The full job must declare requires='smoke_slice' so the scheduler "
        "blocks it until smoke passes (R16); "
        f"got requires={full_job.requires!r}"
    )


def test_smoke_fail_prevents_full_regression_being_enqueued() -> None:
    """Given a small diff plan where the smoke slice result is 'failed',
    When evaluate_plan is called with smoke_result='failed',
    Then no full regression job is included in the enqueued set.

    TC-M4-16a | R16 | spec-delta §R16 smoke gate — fail-stops-full | M4-T07r.
    """
    from litmus.runner.scheduler import evaluate_plan  # noqa: F401

    diff = {
        "diff_kind": "prompt",
        "size": "small",
        "diff_payload": {"new": "strict"},
    }
    plan = plan_regression(diff)
    enqueued = evaluate_plan(plan, smoke_result="failed")
    full_jobs = [j for j in enqueued if j.kind == "full"]
    assert len(full_jobs) == 0, (
        "Smoke failure must prevent the full regression from being enqueued (R16); "
        f"got {len(full_jobs)} full job(s) enqueued after smoke fail"
    )


# ---------------------------------------------------------------------------
# TC-M4-16b — cost_so_far present on progress/report payload (R16)
# ---------------------------------------------------------------------------


def test_progress_payload_includes_cost_so_far(migrated_db_url: str) -> None:
    """Given a Run row with a known cost_so_far,
    When GET /runs/{id}/progress is called,
    Then the response JSON includes a non-negative 'cost_so_far' field.

    TC-M4-16b | R16 | spec-delta §R16 'cost always visible' +
    design §"API surface" GET /runs/{id}/progress | M4-T07r.
    """
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from litmus.api.app import create_app
    from litmus.db.models import Run

    engine = create_engine(migrated_db_url)
    run_id = uuid.uuid4()
    expected_cost = Decimal("0.042")
    with Session(engine) as session:
        session.add(Run(id=run_id, status="completed", cost_so_far=expected_cost))
        session.commit()
    engine.dispose()

    client = TestClient(create_app(database_url=migrated_db_url), raise_server_exceptions=True)
    resp = client.get(f"/runs/{run_id}/progress")
    assert resp.status_code == 200, (
        f"GET /runs/{{id}}/progress must return 200 (R16 cost always visible); "
        f"got {resp.status_code}: {resp.text}"
    )
    body = resp.json()
    assert "cost_so_far" in body, (
        "Progress payload must include 'cost_so_far' (R16); "
        f"got keys: {sorted(body)!r}"
    )
    assert float(body["cost_so_far"]) >= 0, (
        f"cost_so_far must be non-negative; got {body['cost_so_far']!r}"
    )
