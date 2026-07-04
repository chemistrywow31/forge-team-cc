"""golden/seed.py — Synthetic worked-example standard seed (Q2, M3-T10).

Ships a complete worked example that serves as the scoreable standard M4 needs:
    Standard → StandardVersion → 2 SpecDimensions →
    GoldenSet → 10 GoldenItems (4 synthetic ≤ 40% cap, 3 production, 3 expert) →
    JudgeConfig (example judge configuration).

Designed to be invoked by scripts/seed-synthetic-standard.py which is called
from scripts/dev-bootstrap.sh (roadmap §6 finalised in M3-T10).

Idempotency guarantee (required by progress-management §2 idempotency rule):
all entities are keyed by fixed UUIDs.  Non-ENUM entities use SESSION.get() +
skip; golden_item uses raw SQL INSERT … ON CONFLICT (id) DO NOTHING because
the provenance_kind PostgreSQL ENUM requires an explicit ::provenance_kind cast
that the ORM Text mapping cannot supply automatically (psycopg3 strict typing).

Requirements: R9 (provenance NOT NULL + ≤40% synthetic cap), Q2 (synthetic example).
Milestone: M3 (plan/m3-seed-synthetic.md task M3-T10).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import text
from sqlalchemy.orm import Session

from litmus.db.models import (
    GoldenSet,
    JudgeConfig,
    SpecDimension,
    Standard,
    StandardVersion,
)

# ---------------------------------------------------------------------------
# Fixed seed UUIDs — deterministic keys guarantee idempotent re-runs.
# Namespace: 00000000-0000-0000-0000-0000000000XX (M3-T10 seed entities)
# ---------------------------------------------------------------------------

_STANDARD_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000001")
_VERSION_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000002")
_DIM_ACCURACY_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000003")
_DIM_FLUENCY_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000004")
_GOLDEN_SET_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000005")
_JUDGE_CONFIG_ID: Final[uuid.UUID] = uuid.UUID("00000000-0000-0000-0000-000000000006")

# 10 golden items: 4 synthetic (40% = cap), 3 production, 3 expert (R9).
# Namespace: 00000000-0000-0000-0001-XXXXXXXXXXXX
_ITEMS: Final[tuple[tuple[uuid.UUID, str], ...]] = (
    (uuid.UUID("00000000-0000-0000-0001-000000000001"), "synthetic"),
    (uuid.UUID("00000000-0000-0000-0001-000000000002"), "synthetic"),
    (uuid.UUID("00000000-0000-0000-0001-000000000003"), "synthetic"),
    (uuid.UUID("00000000-0000-0000-0001-000000000004"), "synthetic"),
    (uuid.UUID("00000000-0000-0000-0001-000000000005"), "production"),
    (uuid.UUID("00000000-0000-0000-0001-000000000006"), "production"),
    (uuid.UUID("00000000-0000-0000-0001-000000000007"), "production"),
    (uuid.UUID("00000000-0000-0000-0001-000000000008"), "expert"),
    (uuid.UUID("00000000-0000-0000-0001-000000000009"), "expert"),
    (uuid.UUID("00000000-0000-0000-0001-000000000010"), "expert"),
)

# Stable timestamp for all seed entities.
_SEED_TS: Final[datetime] = datetime(2026, 1, 1, tzinfo=UTC)

# Raw SQL for golden_item: the provenance_kind ENUM column requires explicit
# type casting.  SQLAlchemy text() mishandles :param::enum_type (the :: cast
# operator adjacent to a named param confuses the parser); CAST(:prov AS
# provenance_kind) is the portable workaround.  ON CONFLICT (id) DO NOTHING
# provides idempotency equivalent to the ORM get/skip pattern.
_INSERT_GOLDEN_ITEM = text(
    "INSERT INTO golden_item"
    " (id, golden_set_id, provenance, ground_truth,"
    "  ground_truth_author_kind, labels, kappa, embedding, memorization_flag)"
    " VALUES"
    " (:id, :gsid, CAST(:prov AS provenance_kind), :gt, :gtk, NULL, NULL, NULL, NULL)"
    " ON CONFLICT (id) DO NOTHING"
)


# ---------------------------------------------------------------------------
# Public builder
# ---------------------------------------------------------------------------


def build_synthetic_worked_example(session: Session) -> None:
    """Upsert the full synthetic worked-example standard into *session*.

    Entities created (idempotent — re-run leaves counts and values unchanged):
      Standard → StandardVersion → 2 SpecDimensions → GoldenSet →
      10 GoldenItems (4 synthetic ≤ 40% cap, 3 production, 3 expert) → JudgeConfig.

    The function calls ``session.commit()`` before returning.  Callers must
    pass an open Session; they are responsible for connection lifecycle.

    Args:
        session: An open SQLAlchemy :class:`sqlalchemy.orm.Session` instance.
    """
    # 1. Standard ─────────────────────────────────────────────────────────────
    if session.get(Standard, _STANDARD_ID) is None:
        session.add(
            Standard(
                id=_STANDARD_ID,
                name="Synthetic Worked-Example Standard (M3-T10)",
                created_at=_SEED_TS,
            )
        )
        session.flush()

    # 2. StandardVersion (state=draft; fingerprint/produced_by set at real use-time)
    if session.get(StandardVersion, _VERSION_ID) is None:
        session.add(
            StandardVersion(
                id=_VERSION_ID,
                standard_id=_STANDARD_ID,
                state="draft",
                fingerprint=None,
                produced_by=None,
                created_at=_SEED_TS,
            )
        )
        session.flush()

    # 3. SpecDimensions ───────────────────────────────────────────────────────
    if session.get(SpecDimension, _DIM_ACCURACY_ID) is None:
        session.add(
            SpecDimension(
                id=_DIM_ACCURACY_ID,
                standard_version_id=_VERSION_ID,
                name="Accuracy",
                threshold=None,
                non_negotiable=True,
            )
        )
    if session.get(SpecDimension, _DIM_FLUENCY_ID) is None:
        session.add(
            SpecDimension(
                id=_DIM_FLUENCY_ID,
                standard_version_id=_VERSION_ID,
                name="Fluency",
                threshold=None,
                non_negotiable=False,
            )
        )
    session.flush()

    # 4. GoldenSet ────────────────────────────────────────────────────────────
    if session.get(GoldenSet, _GOLDEN_SET_ID) is None:
        session.add(GoldenSet(id=_GOLDEN_SET_ID, version="v1-synthetic"))
        session.flush()

    # 5. GoldenItems — raw SQL required for provenance_kind ENUM cast (psycopg3)
    #    4 synthetic (≤ 40% cap) + 3 production + 3 expert = 10 total (R9).
    for item_id, provenance in _ITEMS:
        session.execute(
            _INSERT_GOLDEN_ITEM,
            {
                "id": item_id,
                "gsid": _GOLDEN_SET_ID,
                "prov": provenance,
                "gt": "[synthetic-placeholder]",
                "gtk": "human_sme",
            },
        )

    # 6. JudgeConfig (example judge used against the synthetic standard) ─────
    if session.get(JudgeConfig, _JUDGE_CONFIG_ID) is None:
        session.add(
            JudgeConfig(
                id=_JUDGE_CONFIG_ID,
                fingerprint="synthetic-judge-v1",
                model="gpt-4o",
                version="2024-01",
                prompt="[synthetic-placeholder-prompt]",
                params={"temperature": 0.0},
            )
        )
        session.flush()

    session.commit()
