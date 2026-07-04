#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Step 1: Install/sync all project dependencies.
uv sync

# Step 2: Ensure the database exists (DATABASE_URL must be set).
: "${DATABASE_URL:?DATABASE_URL must be set}"

# Step 3: Run Alembic migrations to bring the schema to head.
"$SCRIPT_DIR/migrate.sh"

# Step 4: Seed synthetic standard dataset.
# TODO (M3 — roadmap §6 Q2): uncomment when seed-synthetic-standard.py ships.
# uv run python scripts/seed-synthetic-standard.py
