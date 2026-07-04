"""Integration tests: trigger matrix — 5 change classes → declared actions (M4-T04r).

TC-M4-13a (R13): prompt diff → ChangeSet opens regression_running + full regression dispatched
TC-M4-13b (R13): prompt diff ChangeSet result carries paired Δ + CI per slice
TC-M4-13c (R13): model change → full_regression + three_column_report declared
TC-M4-13d (R13): rubric change → judge_recalibration + replay_trigger declared
TC-M4-13e (R13): dataset change → baseline_invalidation + contamination_check declared
TC-M4-13f (R13): judge change → meta_regression + scoring_blocked_until_recalibrated declared

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.routers.changesets'
(M4-T04 creates src/litmus/api/routers/changesets.py + src/litmus/api/services/regression.py;
this file is the RED harness.)

Requirements: R13 (§4.2, §5.1 trigger matrix: any of prompt/model/rubric/judge/dataset MUST
open a ChangeSet, run full regression vs the current Baseline, and produce a paired diff result).
Source: spec-delta.md §R13; design.md §"API surface"; plan m4b-trigger-changeset.md M4-T04r.
Milestone: M4b.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T04 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.routers.changesets'
# ---------------------------------------------------------------------------
from litmus.api.routers.changesets import router as changesets_router  # RED anchor  # noqa: F401

# ---------------------------------------------------------------------------
# §5.1 trigger matrix constants: (diff_kind, expected_declared_actions).
# Each row is one change class from the trigger matrix; asserted individually
# per the dispatch constraint "matrix rows asserted individually".
# ---------------------------------------------------------------------------
_TRIGGER_MATRIX: list[tuple[str, list[str]]] = [
    ("prompt", ["full_regression", "paired_diff"]),
    ("model", ["full_regression", "three_column_report"]),
    ("rubric", ["judge_recalibration", "replay_trigger"]),
    ("dataset", ["baseline_invalidation", "contamination_check"]),
    ("judge", ["meta_regression", "scoring_blocked_until_recalibrated"]),
]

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
            "alembic upgrade head failed (migration absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture(scope="module")
def client(migrated_db_url: str) -> TestClient:
    """TestClient for the Litmus app including the changesets router (M4-T04)."""
    from litmus.api.app import create_app

    return TestClient(create_app(database_url=migrated_db_url), raise_server_exceptions=True)


@pytest.fixture()
def baseline_id(migrated_db_url: str) -> str:
    """Seed a baselined fingerprint + frozen Baseline row and return its id.

    Ephemeral: the helper is expected to roll back the seeded rows after the test
    (caller-managed transaction scope per the project integration-test convention).
    """
    from litmus.api.services.regression import seed_test_baseline

    return seed_test_baseline(migrated_db_url)


# ---------------------------------------------------------------------------
# TC-M4-13a — prompt diff opens ChangeSet in regression_running (R13)
# ---------------------------------------------------------------------------


def test_prompt_diff_opens_changeset_regression_running(
    client: TestClient, baseline_id: str
) -> None:
    """Given a prompt diff is declared,
    When POST /changesets is called with diff_kind='prompt',
    Then a ChangeSet opens in 'regression_running' state and the response
    references the current Baseline being regressed against.

    TC-M4-13a | R13 | spec-delta §R13 + design.md §"API surface" | M4-T04r.
    §4.2 lifecycle: opened → regression_running (immediately on open).
    """
    response = client.post(
        "/changesets",
        json={
            "diff_kind": "prompt",
            "diff_payload": {
                "old": "You are a judge.",
                "new": "You are a strict judge.",
            },
            "baseline_id": baseline_id,
        },
    )
    assert response.status_code in (200, 201, 202), (
        f"POST /changesets must return 2xx; got {response.status_code}: {response.text}"
    )
    body = response.json()
    assert body.get("status") == "regression_running", (
        "ChangeSet must open in 'regression_running' state (§4.2); "
        f"got status={body.get('status')!r}"
    )
    assert "id" in body, "Response must include a ChangeSet 'id' field"
    assert "baseline_id" in body, (
        "Response must reference the Baseline being regressed against (R13 — full regression vs "
        "current Baseline)"
    )
    assert body.get("baseline_id") == baseline_id, (
        f"ChangeSet must regress vs the seeded Baseline (R13); "
        f"got baseline_id={body.get('baseline_id')!r}, expected {baseline_id!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-13b — ChangeSet result carries paired Δ + CI per slice (R13)
# ---------------------------------------------------------------------------


def test_prompt_diff_result_carries_paired_diff_per_slice(
    client: TestClient, baseline_id: str
) -> None:
    """Given a prompt diff ChangeSet has completed its regression Run,
    When GET /changesets/{id}/result is called for a completed ChangeSet,
    Then the result contains 'paired_diff' with delta + CI (ci_lower, ci_upper)
    for every slice.

    TC-M4-13b | R13 | spec-delta §R13 (paired difference per slice) | M4-T04r.
    Paired Δ + CI computed by M4a stats primitives (TC-M4-14a, TC-M4-14c).
    In the test environment the regression Run is expected to complete
    synchronously (or M4-T04 provides a blocking GET).
    """
    # Open the changeset
    open_resp = client.post(
        "/changesets",
        json={
            "diff_kind": "prompt",
            "diff_payload": {
                "old": "You are a judge.",
                "new": "You are a strict judge.",
            },
            "baseline_id": baseline_id,
        },
    )
    assert open_resp.status_code in (200, 201, 202), (
        f"POST /changesets must succeed; got {open_resp.status_code}: {open_resp.text}"
    )
    changeset_id = open_resp.json()["id"]

    # Retrieve the result (M4-T04 contract: blocks until terminal in test mode)
    result_resp = client.get(f"/changesets/{changeset_id}/result")
    assert result_resp.status_code == 200, (
        f"GET /changesets/{changeset_id}/result must return 200; "
        f"got {result_resp.status_code}: {result_resp.text}"
    )
    body = result_resp.json()
    paired_diff = body.get("paired_diff")
    assert paired_diff is not None, (
        "ChangeSet result must include a non-null 'paired_diff' after regression completes (R13)"
    )
    assert isinstance(paired_diff, dict), (
        f"'paired_diff' must be a dict mapping slice_name → {{delta, ci_lower, ci_upper}}; "
        f"got {type(paired_diff).__name__}"
    )
    assert len(paired_diff) > 0, "paired_diff must contain at least one slice result"
    for slice_name, slice_result in paired_diff.items():
        assert "delta" in slice_result, (
            f"Slice {slice_name!r}: paired_diff entry must include 'delta'; "
            f"got keys: {sorted(slice_result)!r}"
        )
        assert "ci_lower" in slice_result, (
            f"Slice {slice_name!r}: paired_diff entry must include 'ci_lower'; "
            f"got keys: {sorted(slice_result)!r}"
        )
        assert "ci_upper" in slice_result, (
            f"Slice {slice_name!r}: paired_diff entry must include 'ci_upper'; "
            f"got keys: {sorted(slice_result)!r}"
        )
        assert slice_result["ci_lower"] <= slice_result["ci_upper"], (
            f"Slice {slice_name!r}: ci_lower must be ≤ ci_upper; "
            f"got ci_lower={slice_result['ci_lower']}, ci_upper={slice_result['ci_upper']}"
        )


# ---------------------------------------------------------------------------
# TC-M4-13a/13c/13d/13e/13f — trigger matrix: all 5 change classes (R13)
# POST /changesets with each diff_kind → declared_actions matches §5.1 row.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "diff_kind,expected_actions",
    _TRIGGER_MATRIX,
    ids=["prompt", "model", "rubric", "dataset", "judge"],
)
def test_trigger_matrix_declared_actions(
    client: TestClient,
    baseline_id: str,
    diff_kind: str,
    expected_actions: list[str],
) -> None:
    """Given a change of class diff_kind is declared,
    When POST /changesets is called,
    Then the response includes all expected declared_actions for that §5.1 row.

    TC-M4-13a (prompt) | TC-M4-13c (model) | TC-M4-13d (rubric) |
    TC-M4-13e (dataset) | TC-M4-13f (judge) | R13 | M4-T04r.
    Each row of the §5.1 trigger matrix is asserted individually
    (dispatch constraint: "matrix rows asserted individually").
    """
    response = client.post(
        "/changesets",
        json={
            "diff_kind": diff_kind,
            "diff_payload": {"changed": True},
            "baseline_id": baseline_id,
        },
    )
    assert response.status_code in (200, 201, 202), (
        f"POST /changesets [{diff_kind}] must return 2xx; "
        f"got {response.status_code}: {response.text}"
    )
    body = response.json()
    declared = body.get("declared_actions", [])
    missing = [a for a in expected_actions if a not in declared]
    assert not missing, (
        f"diff_kind={diff_kind!r}: declared_actions is missing {missing!r} "
        f"per §5.1 trigger matrix; got declared_actions={declared!r}"
    )
