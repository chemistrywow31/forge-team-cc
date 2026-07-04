"""Integration tests: 30-day historical replay + publish-gating — M5-T03r.

TC-R17-1 (R17, §5.3, master TC-036): run_replay(version_id, window_days=30,
         scored_samples=[...], db=db) returns a ReplayReport carrying:
         flip_rate, flip_distribution (per-slice dict), interception_rate_change,
         pass_to_fail_count, pass_to_fail_base, fail_to_pass_count, fail_to_pass_base.
         Numeric assertions verified on a deterministic 10-sample fixture:
         4 PASS→FAIL, 3 FAIL→PASS, 3 unchanged across 2 slices.

TC-R17-2 (R17, §5.3, DoD 4, master TC-036): A StandardVersion in
         approved_direction is blocked from publishing (GuardFailed) until
         a completed replay report exists; once run_replay has been called
         (replay report persisted to DB), the transition guard is satisfied.

RED: all tests fail at collection with:
    ModuleNotFoundError: No module named 'litmus.replay'
M5-T03 creates src/litmus/replay/backtest.py and makes these tests GREEN.

Requirements: R17 (§5.3, §1.2 F6, DoD 4, U5).
Source: spec-delta.md §R17; plan m5b-replay.md M5-T03r;
        design.md §"CLI command map" (replay --window 30d).
Milestone: M5 (master TC-036).
"""

from __future__ import annotations

import os
import subprocess
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from litmus.db.models import Run, RunResult, Standard
from litmus.db.models import StandardVersion as SvOrm
from litmus.domain import StandardVersionState as S

# ---------------------------------------------------------------------------
# RED anchor — litmus.replay.backtest does not exist until M5-T03 creates it.
# This top-level import causes ModuleNotFoundError at collection time; ALL
# tests in this module fail for the right reason (absent module, not a test
# defect).  M5-T03 creates src/litmus/replay/backtest.py.
# ---------------------------------------------------------------------------
from litmus.replay.backtest import ReplayReport, run_replay  # RED anchor  # noqa: F401
from litmus.statemachine.standard_version_sm import (
    GuardFailed,
    GuardInputs,
    transition,
)

_LITMUS_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Deterministic scored fixture — 10 items, 2 slices, no live provider.
#
# Slice layout (5 items each):
#   slice_a indices 0-4:  old=[P,P,P,P,F]  new=[F,F,F,F,P]
#   slice_b indices 5-9:  old=[F,F,P,P,F]  new=[P,P,P,P,F]
#
# Expected aggregate outcomes:
#   flip_rate          = 7 / 10 = 0.70
#   pass_to_fail_count = 4  (items 0,1,2,3 — old PASS → new FAIL)
#   pass_to_fail_base  = 6  (total old-PASS items: 0,1,2,3,7,8)
#   fail_to_pass_count = 3  (items 4,5,6 — old FAIL → new PASS)
#   fail_to_pass_base  = 4  (total old-FAIL items: 4,5,6,9)
#
# Per-slice flip distribution:
#   slice_a: pass_to_fail=4, fail_to_pass=1
#   slice_b: pass_to_fail=0, fail_to_pass=2
# ---------------------------------------------------------------------------
_SLICES = [
    "slice_a",
    "slice_a",
    "slice_a",
    "slice_a",
    "slice_a",
    "slice_b",
    "slice_b",
    "slice_b",
    "slice_b",
    "slice_b",
]
_OLD_VERDICTS = ["PASS", "PASS", "PASS", "PASS", "FAIL", "FAIL", "FAIL", "PASS", "PASS", "FAIL"]
_NEW_VERDICTS = ["FAIL", "FAIL", "FAIL", "FAIL", "PASS", "PASS", "PASS", "PASS", "PASS", "FAIL"]

# Pre-built scored_samples list passed to run_replay in all TC-R17-1 tests.
_SCORED_SAMPLES: list[dict[str, str]] = [
    {"slice": sl, "old_verdict": old_v, "new_verdict": new_v}
    for sl, old_v, new_v in zip(_SLICES, _OLD_VERDICTS, _NEW_VERDICTS)
]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head against the ephemeral container."""
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=_LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(f"alembic upgrade head failed: {result.stderr}")
    return pg_url


@pytest.fixture(scope="module")
def db_engine(migrated_db_url: str):
    engine = create_engine(migrated_db_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="module")
def version_id_in_approved_direction(db_engine) -> uuid.UUID:
    """Seed Standard + StandardVersion in approved_direction; return the version UUID.

    The version's production run_results are represented by _SCORED_SAMPLES
    (pre-computed old/new verdicts); no live scorer is called during tests.
    """
    with Session(db_engine) as session:
        std = Standard(
            id=uuid.uuid4(),
            name="replay-test-standard",
            created_at=datetime.now(UTC),
        )
        session.add(std)
        session.flush()

        sv = SvOrm(
            id=uuid.uuid4(),
            standard_id=std.id,
            state="approved_direction",
            produced_by="user_alpha",
            created_at=datetime.now(UTC),
        )
        session.add(sv)
        session.flush()

        # Seed production run_results so run_replay can locate the version's
        # production output history (the window query).  Old verdicts come from
        # RunResult.verdict; new verdicts are supplied via scored_samples kwarg.
        base_run = Run(
            id=uuid.uuid4(),
            fingerprint=f"fp-replay-{sv.id}",
            status="completed",
            cost_so_far=Decimal("0"),
        )
        session.add(base_run)
        session.flush()

        for idx, old_v in enumerate(_OLD_VERDICTS):
            rr = RunResult(
                id=uuid.uuid4(),
                run_id=base_run.id,
                item_id=uuid.uuid4(),
                verdict=old_v,
                reasoning=f"old verdict item {idx}",
                cost=Decimal("0.001"),
                latency=Decimal("1.0"),
            )
            session.add(rr)

        session.commit()
        return sv.id


# ---------------------------------------------------------------------------
# TC-R17-1 — run_replay returns a complete ReplayReport with all required
#             fields and correct values for the deterministic fixture.
# ---------------------------------------------------------------------------


class TestReplayReportFields:
    """TC-R17-1 (R17, §5.3): run_replay returns a ReplayReport with all spec fields."""

    def test_flip_rate_is_float_in_unit_interval(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert isinstance(report.flip_rate, float)
        assert 0.0 <= report.flip_rate <= 1.0

    def test_flip_rate_correct_for_deterministic_fixture(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        """7 of 10 samples flip → flip_rate = 0.70."""
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert report.flip_rate == pytest.approx(0.70, abs=1e-6)

    def test_pass_to_fail_count_and_base_present_and_correct(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert hasattr(report, "pass_to_fail_count"), "ReplayReport.pass_to_fail_count missing"
        assert hasattr(report, "pass_to_fail_base"), "ReplayReport.pass_to_fail_base missing"
        assert report.pass_to_fail_count == 4
        assert report.pass_to_fail_base == 6  # 6 items had old_verdict PASS

    def test_fail_to_pass_count_and_base_present_and_correct(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert hasattr(report, "fail_to_pass_count"), "ReplayReport.fail_to_pass_count missing"
        assert hasattr(report, "fail_to_pass_base"), "ReplayReport.fail_to_pass_base missing"
        assert report.fail_to_pass_count == 3
        assert report.fail_to_pass_base == 4  # 4 items had old_verdict FAIL

    def test_flip_distribution_is_per_slice_dict_with_required_keys(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert isinstance(report.flip_distribution, dict), (
            "flip_distribution must be a dict keyed by slice name"
        )
        assert set(report.flip_distribution.keys()) == {"slice_a", "slice_b"}
        for slice_name, dist in report.flip_distribution.items():
            assert "pass_to_fail" in dist, (
                f"slice {slice_name!r}: flip_distribution entry missing 'pass_to_fail'"
            )
            assert "fail_to_pass" in dist, (
                f"slice {slice_name!r}: flip_distribution entry missing 'fail_to_pass'"
            )

    def test_interception_rate_change_is_float(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert hasattr(report, "interception_rate_change"), (
            "ReplayReport must expose interception_rate_change"
        )
        assert isinstance(report.interception_rate_change, float)

    def test_report_persisted_and_has_id(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        """run_replay must persist the report record and return its id (needed by TC-R17-2)."""
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        assert hasattr(report, "id"), "ReplayReport must carry the persisted record id"
        assert report.id is not None


# ---------------------------------------------------------------------------
# TC-R17-2 — publish blocked without replay report; succeeds after it exists.
# ---------------------------------------------------------------------------


class TestPublishGating:
    """TC-R17-2 (R17, §5.3, DoD 4): baselined→published requires a replay report.

    §4.1 publish edge is baselined→published (approved_direction→published is an
    illegal skip asserted by TC-003).  §5.3 requires the replay report to exist
    before publish; M5-T03 step 3 adds a replay_report_id guard to the
    baselined→published transition in standard_version_sm.py.
    """

    def test_publish_blocked_without_replay_report(self) -> None:
        """baselined→published with replay_report_id=None raises GuardFailed."""
        with pytest.raises(GuardFailed):
            transition(
                from_state=S.baselined,
                to_state=S.published,
                guards=GuardInputs(replay_report_id=None),
            )

    def test_publish_succeeds_after_replay_report_exists(
        self,
        version_id_in_approved_direction: uuid.UUID,
        db_engine,
    ) -> None:
        """After run_replay persists a report, baselined→published is allowed."""
        with Session(db_engine) as db:
            report: ReplayReport = run_replay(
                version_id=version_id_in_approved_direction,
                window_days=30,
                scored_samples=_SCORED_SAMPLES,
                db=db,
            )
        result = transition(
            from_state=S.baselined,
            to_state=S.published,
            guards=GuardInputs(replay_report_id=report.id),
        )
        assert result == S.published
