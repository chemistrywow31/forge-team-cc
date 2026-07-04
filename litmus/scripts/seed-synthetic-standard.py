#!/usr/bin/env python3
"""scripts/seed-synthetic-standard.py — Seed the synthetic worked-example standard.

Thin __main__ entry point: reads DATABASE_URL from the environment, opens a
SQLAlchemy session, and delegates all logic to
``litmus.golden.seed.build_synthetic_worked_example``.

Usage (invoked by scripts/dev-bootstrap.sh after ``alembic upgrade head``):
    DATABASE_URL=postgresql+psycopg://... uv run python scripts/seed-synthetic-standard.py

Roadmap §6 (M3-T10): dev-bootstrap.sh finalized to invoke this script.
"""

from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from litmus.golden.seed import build_synthetic_worked_example


def main() -> None:
    """Entry point: seed the synthetic worked-example standard."""
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL must be set.", file=sys.stderr)
        sys.exit(1)

    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            build_synthetic_worked_example(session)
        print("Synthetic worked-example standard seeded successfully.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
