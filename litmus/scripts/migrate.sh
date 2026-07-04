#!/usr/bin/env bash
set -euo pipefail

# Run Alembic migrations to the latest revision (idempotent).
uv run alembic upgrade head
