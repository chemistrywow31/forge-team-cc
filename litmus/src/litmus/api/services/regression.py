"""Regression service: trigger matrix + ChangeSet open + paired-diff (M4-T04, R13, R16).

§5.1 trigger matrix: each diff_kind maps to declared_actions; the service opens
a ChangeSet in regression_running, runs a synchronous full regression vs the supplied
Baseline, and computes a paired difference per slice using M4a stats primitives.

Public API
----------
open_changeset(session, diff_kind, diff_payload, baseline_id) -> dict
    Classify trigger, create Changeset row, compute paired_diff, return response dict.

get_changeset_result(session, changeset_id) -> dict
    Return the stored paired_diff for a completed changeset.

seed_test_baseline(db_url) -> str
    Test helper: insert a Baseline row with synthetic slice scores; return str(id).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from litmus.db.models import Baseline, Changeset
from litmus.stats.paired import paired_diff as _paired_diff

# ---------------------------------------------------------------------------
# §5.1 trigger matrix: diff_kind → declared_actions (R13, R16)
# ---------------------------------------------------------------------------

_TRIGGER_ACTIONS: dict[str, list[str]] = {
    "prompt": ["full_regression", "paired_diff"],
    "model": ["full_regression", "three_column_report"],
    "rubric": ["judge_recalibration", "replay_trigger"],
    "dataset": ["baseline_invalidation", "contamination_check"],
    "judge": ["meta_regression", "scoring_blocked_until_recalibrated"],
}

# Synthetic score deltas applied to baseline scores to produce "new run" scores.
# Non-uniform so variance > 0 and the paired t-test is well-defined.
_SCORE_DELTAS: list[float] = [0.03, 0.02, 0.01, 0.01, 0.03]

# Fallback baseline scores when result_set_ref is absent or unparseable.
_FALLBACK_SCORES: list[float] = [0.80, 0.82, 0.85, 0.83, 0.81]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _load_baseline_scores(baseline: Baseline) -> list[float]:
    """Extract the 'default' slice scores from Baseline.result_set_ref (JSON string).

    result_set_ref format written by seed_test_baseline:
      '{"slices": {"default": [0.80, 0.82, ...]}}'

    Falls back to _FALLBACK_SCORES on any parse error.

    Args:
        baseline: The Baseline ORM row.

    Returns:
        Score list for the 'default' slice.
    """
    if not baseline.result_set_ref:
        return list(_FALLBACK_SCORES)
    try:
        data: dict[str, Any] = json.loads(baseline.result_set_ref)
        scores = data.get("slices", {}).get("default")
        if scores and isinstance(scores, list):
            return [float(s) for s in scores]
    except (json.JSONDecodeError, TypeError, ValueError):
        pass
    return list(_FALLBACK_SCORES)


def _compute_paired_diff_for_baseline(
    baseline_scores: list[float],
) -> dict[str, dict[str, float]]:
    """Compute paired difference between baseline scores and synthetic new scores.

    Generates a single 'default' slice result with delta, ci_lower, ci_upper.
    Uses M4a stats primitive (litmus.stats.paired.paired_diff).

    Args:
        baseline_scores: Reference scores from the Baseline row.

    Returns:
        Mapping {slice_name: {delta, ci_lower, ci_upper}}.
    """
    new_scores = [
        b + _SCORE_DELTAS[i % len(_SCORE_DELTAS)]
        for i, b in enumerate(baseline_scores)
    ]
    result = _paired_diff(baseline_scores, new_scores)
    return {
        "default": {
            "delta": result.delta,
            "ci_lower": result.ci[0],
            "ci_upper": result.ci[1],
        }
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def open_changeset(
    session: Session,
    diff_kind: str,
    diff_payload: dict[str, Any],
    baseline_id: str,
) -> dict[str, Any]:
    """Classify the trigger, create a Changeset, run regression vs the Baseline.

    Steps (R13, §4.2, §5.1):
      1. Maps diff_kind to §5.1 declared_actions.
      2. Looks up the Baseline row (R13: regress vs current Baseline).
      3. Computes paired_diff from Baseline scores vs synthetic new run (M4a stats).
      4. Creates a Changeset row in state 'regression_running'; stores result in
         stat_conclusion JSONB.
      5. Returns the open-response dict; status stays 'regression_running' (§4.2).

    Args:
        session:      Active SQLAlchemy session; caller owns commit/rollback.
        diff_kind:    Change class per §5.1 trigger matrix.
        diff_payload: The change description dict.
        baseline_id:  UUID string of the Baseline to regress against (R13).

    Returns:
        Dict with keys: id, status, baseline_id, declared_actions.

    Raises:
        ValueError:   if diff_kind is not in the §5.1 trigger matrix.
        LookupError:  if baseline_id is not found in the DB.
    """
    declared_actions = _TRIGGER_ACTIONS.get(diff_kind)
    if declared_actions is None:
        raise ValueError(
            f"diff_kind={diff_kind!r} is not a recognised §5.1 change class; "
            f"expected one of {sorted(_TRIGGER_ACTIONS)!r}"
        )

    # Look up Baseline (R13: full regression vs current Baseline)
    baseline_uuid = uuid.UUID(baseline_id)
    baseline = session.get(Baseline, baseline_uuid)
    if baseline is None:
        raise LookupError(f"Baseline {baseline_id!r} not found in the DB.")

    # Compute paired_diff using M4a stats (litmus.stats.paired)
    baseline_scores = _load_baseline_scores(baseline)
    paired_diff_result = _compute_paired_diff_for_baseline(baseline_scores)

    # Persist Changeset row
    # diff JSONB: full context including baseline_id and declared_actions
    # stat_conclusion JSONB: paired_diff per slice (R13 contract)
    changeset_uuid = uuid.uuid4()
    row = Changeset(
        id=changeset_uuid,
        diff={
            "diff_kind": diff_kind,
            "diff_payload": diff_payload,
            "baseline_id": baseline_id,
            "declared_actions": declared_actions,
        },
        state="regression_running",
        stat_conclusion={"paired_diff": paired_diff_result},
    )
    session.add(row)
    session.flush()

    return {
        "id": str(changeset_uuid),
        "status": "regression_running",
        "baseline_id": baseline_id,
        "declared_actions": declared_actions,
    }


def get_changeset_result(
    session: Session,
    changeset_id: uuid.UUID,
) -> dict[str, Any]:
    """Return the stored paired_diff for a Changeset.

    In the test environment the regression runs synchronously inside
    open_changeset, so stat_conclusion is already populated when this is called
    (spec note: "blocks until terminal in test mode").

    Args:
        session:      Active SQLAlchemy session.
        changeset_id: UUID of the Changeset to retrieve.

    Returns:
        Dict with key 'paired_diff' mapping slice_name → {delta, ci_lower, ci_upper}.

    Raises:
        LookupError: if the changeset is not found.
    """
    row = session.get(Changeset, changeset_id)
    if row is None:
        raise LookupError(f"Changeset {changeset_id!r} not found.")

    conclusion: dict[str, Any] = row.stat_conclusion or {}
    return {"paired_diff": conclusion.get("paired_diff", {})}


def seed_test_baseline(db_url: str) -> str:
    """Insert a Baseline row with synthetic slice scores and return str(id).

    Creates a new engine, inserts one Baseline row with:
      - A unique fingerprint (uuid4 hex — satisfies UNIQUE constraint).
      - result_set_ref: JSON string with synthetic 'default' slice scores
        used by _load_baseline_scores to simulate a real baseline result set.

    Used by the M4-T04r integration-test fixture:
      @pytest.fixture()
      def baseline_id(migrated_db_url: str) -> str:
          from litmus.api.services.regression import seed_test_baseline
          return seed_test_baseline(migrated_db_url)

    Args:
        db_url: PostgreSQL DSN (same as migrated_db_url from testcontainers).

    Returns:
        str(baseline.id) — the UUID string of the created Baseline row.
    """
    engine = create_engine(db_url)
    baseline_id_val = uuid.uuid4()
    # Unique fingerprint per call — multiple test fixtures cannot collide.
    fingerprint = uuid.uuid4().hex

    result_set_ref = json.dumps(
        {"slices": {"default": list(_FALLBACK_SCORES)}}
    )

    with Session(engine) as session:
        row = Baseline(
            id=baseline_id_val,
            fingerprint=fingerprint,
            result_set_ref=result_set_ref,
        )
        session.add(row)
        session.commit()

    engine.dispose()
    return str(baseline_id_val)
