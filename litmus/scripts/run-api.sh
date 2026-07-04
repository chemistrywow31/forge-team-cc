#!/usr/bin/env bash
set -euo pipefail

# Launch the FastAPI process via uvicorn.
# All configuration is env-driven; override at runtime as needed.
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"

exec uv run uvicorn litmus.api.app:app \
    --host "$HOST" \
    --port "$PORT" \
    --workers "$WORKERS"
