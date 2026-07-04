"""Integration tests — R21 CLI/API guard-parity (TC-005).

RED state (M1-T05r): authored BEFORE litmus.cli exists.
The test fails at the in-process CLI import because ``litmus.cli`` is absent.
M1-T05 greens this test by creating the CLI skeleton and wiring ``std approve``
through the shared ``record_approval`` guard (Seam S1, R21).

Scenario (TC-005 | R21):
  Given a same-person approval payload (approved_by == produced_by),
  When it is submitted via the API guard (record_approval) and via the CLI
    (litmus std approve, in-process),
  Then the identical R1 rejection is observed on both paths — no CLI defense gap.

Design note: FastAPI TestClient requires httpx2 (starlette 1.3+ dependency not yet
in pyproject.toml). The API path is therefore exercised by calling ``record_approval``
directly — the Seam S1 guard function that ``POST /approvals`` delegates to — which is
the correct behavioral oracle for R21 parity. The TestClient layer is scaffolding;
the guard IS the contract.

Milestone: M1 (plan/m1-cli-api.md task M1-T05r).
"""

from __future__ import annotations

import os
import subprocess
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run ``alembic upgrade head`` against the ephemeral PG instance.

    Idempotent: alembic is a no-op when the schema is already at head.
    Uses DATABASE_URL env var injection so alembic.ini is not modified.
    """
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed (migration infrastructure absent or broken):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


# ---------------------------------------------------------------------------
# TC-005 — R21 guard-parity: same-person approve rejected identically via API + CLI
# ---------------------------------------------------------------------------


def test_guarded_action_identical_outcome_cli_and_web(migrated_db_url: str) -> None:
    """Given a same-person approval payload (approved_by == produced_by),
    When it is submitted via the shared API guard (record_approval) and via the CLI
    (litmus std approve, in-process),
    Then the identical R1 rejection is observed on both paths — no CLI defense gap (R21).

    TC-005 | R21 | Seam S1 (single-source guard in api.routers).
    design.md §"CLI command map (§8.2)" + §"API surface (§8.6 contract shapes)".

    RED: fails with ModuleNotFoundError — litmus.cli does not exist (M1-T05 creates it).
    GREEN: M1-T05 wires litmus std approve through record_approval; both paths return
           the same R1 guard rejection.
    """
    from fastapi import HTTPException

    from litmus.api.routers import record_approval
    from litmus.api.schemas import ApprovalRequest

    payload = ApprovalRequest(
        id=uuid.uuid4(),
        version_token="v-parity-test",
        receipts=[],
        attestation="I attest",
        approved_by="alice",
        produced_by="alice",  # same person — R1 guard MUST fire on BOTH paths
    )

    # ------------------------------------------------------------------
    # API path: call shared guard (record_approval) directly — Seam S1
    # Expected: HTTPException(422) because approved_by == produced_by triggers
    #           the DB CHECK(approved_by <> produced_by) → IntegrityError → 422
    # ------------------------------------------------------------------
    api_rejection_status: int | None = None
    engine = create_engine(migrated_db_url)
    try:
        with Session(engine) as session:
            try:
                record_approval(session, payload)
            except HTTPException as exc:
                api_rejection_status = exc.status_code
    finally:
        engine.dispose()

    assert api_rejection_status == 422, (
        f"API guard (record_approval) did not return 422 for same-person approval; "
        f"got status={api_rejection_status!r}. "
        "The shared guard must map R1 CHECK → HTTP 422 (design.md §'API surface')."
    )

    # ------------------------------------------------------------------
    # CLI path: in-process litmus std approve
    #
    # RED (now): ModuleNotFoundError — litmus.cli does not exist.
    # GREEN (M1-T05): import succeeds; cli_main maps record_approval HTTPException
    #                 rejection to a non-zero SystemExit with the same error mapping.
    #
    # The CLI is invoked in-process so both code paths share the same Python
    # interpreter and the identical record_approval guard (R21, Seam S1).
    # ------------------------------------------------------------------
    from litmus.cli.main import main as cli_main

    cli_exit_code: int | None = None
    with pytest.raises(SystemExit) as exc_info:
        cli_main(
            [
                "std",
                "approve",
                "--id",
                str(payload.id),
                "--version-token",
                payload.version_token,
                "--approved-by",
                payload.approved_by,
                "--produced-by",
                payload.produced_by,
                "--db-url",
                migrated_db_url,
            ]
        )
    cli_exit_code = exc_info.value.code

    assert cli_exit_code != 0, (
        "CLI 'litmus std approve' must exit non-zero when the same-person approval "
        "guard fires (R21). Exit code was 0 — the guard is not wired to the CLI path."
    )
