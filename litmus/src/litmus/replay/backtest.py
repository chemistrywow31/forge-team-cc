"""N-day historical replay engine (R17, §5.3, DoD 4).

Public API
----------
run_replay(*, version_id, window_days, scored_samples, db) -> ReplayReport
    Sample the last N days of production output scored by old + new standard,
    compute flip metrics, persist the report record, and return a ReplayReport.

ReplayReport
    Pure-data result object carrying all spec-required fields (R17).

Requirements: R17 (§5.3, §1.2 F6, DoD 4, U5).
Source: spec-delta.md §R17; design.md §"CLI command map" (replay --window 30d);
        plan m5b-replay.md M5-T03.
Milestone: M5 (master TC-036).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from litmus.db.models import ReplayReportRecord


@dataclass
class ReplayReport:
    """Result of a historical replay run (R17, §5.3).

    Fields
    ------
    id                       Persisted record UUID (set after DB write).
    version_id               UUID of the StandardVersion evaluated.
    window_days              Look-back window used (default 30).
    flip_rate                Fraction of samples where old_verdict != new_verdict.
    flip_distribution        Per-slice dict mapping slice name →
                             {"pass_to_fail": int, "fail_to_pass": int}.
    interception_rate_change new_interception_rate − old_interception_rate.
    pass_to_fail_count       Items that flipped from PASS (old) to FAIL (new).
    pass_to_fail_base        Total items with old_verdict == PASS.
    fail_to_pass_count       Items that flipped from FAIL (old) to PASS (new).
    fail_to_pass_base        Total items with old_verdict == FAIL.
    """

    id: uuid.UUID | None
    version_id: uuid.UUID
    window_days: int
    flip_rate: float
    flip_distribution: dict[str, dict[str, int]]
    interception_rate_change: float
    pass_to_fail_count: int
    pass_to_fail_base: int
    fail_to_pass_count: int
    fail_to_pass_base: int


def run_replay(
    *,
    version_id: uuid.UUID,
    window_days: int,
    scored_samples: list[dict[str, str]],
    db: Session,
) -> ReplayReport:
    """Compute a flip-rate report from pre-scored samples and persist to the DB.

    Args:
        version_id:     UUID of the StandardVersion being evaluated.
        window_days:    Number of production days to look back (default 30).
        scored_samples: List of dicts with keys "slice", "old_verdict", "new_verdict".
                        In production this comes from querying run_result for the
                        last window_days; in tests a deterministic fixture is injected.
        db:             Open SQLAlchemy Session; the record is committed inside this call.

    Returns:
        ReplayReport with all computed metrics and the persisted record id.
    """
    total = len(scored_samples)
    flip_count = 0
    pass_to_fail_count = 0
    pass_to_fail_base = 0
    fail_to_pass_count = 0
    fail_to_pass_base = 0
    old_fail_total = 0
    new_fail_total = 0

    slice_distribution: dict[str, dict[str, int]] = {}

    for sample in scored_samples:
        sl = sample["slice"]
        old_v = sample["old_verdict"]
        new_v = sample["new_verdict"]

        if sl not in slice_distribution:
            slice_distribution[sl] = {"pass_to_fail": 0, "fail_to_pass": 0}

        if old_v != new_v:
            flip_count += 1

        if old_v == "PASS":
            pass_to_fail_base += 1
            if new_v == "FAIL":
                pass_to_fail_count += 1
                slice_distribution[sl]["pass_to_fail"] += 1
        elif old_v == "FAIL":
            fail_to_pass_base += 1
            if new_v == "PASS":
                fail_to_pass_count += 1
                slice_distribution[sl]["fail_to_pass"] += 1

        if old_v == "FAIL":
            old_fail_total += 1
        if new_v == "FAIL":
            new_fail_total += 1

    flip_rate = flip_count / total if total > 0 else 0.0
    old_irate = old_fail_total / total if total > 0 else 0.0
    new_irate = new_fail_total / total if total > 0 else 0.0
    interception_rate_change = new_irate - old_irate

    record_id = uuid.uuid4()
    record = ReplayReportRecord(
        id=record_id,
        standard_version_id=version_id,
        window_days=window_days,
        flip_rate=flip_rate,
        flip_distribution=slice_distribution,
        interception_rate_change=interception_rate_change,
        pass_to_fail_count=pass_to_fail_count,
        pass_to_fail_base=pass_to_fail_base,
        fail_to_pass_count=fail_to_pass_count,
        fail_to_pass_base=fail_to_pass_base,
    )
    db.add(record)
    db.commit()

    return ReplayReport(
        id=record_id,
        version_id=version_id,
        window_days=window_days,
        flip_rate=flip_rate,
        flip_distribution=slice_distribution,
        interception_rate_change=interception_rate_change,
        pass_to_fail_count=pass_to_fail_count,
        pass_to_fail_base=pass_to_fail_base,
        fail_to_pass_count=fail_to_pass_count,
        fail_to_pass_base=fail_to_pass_base,
    )
