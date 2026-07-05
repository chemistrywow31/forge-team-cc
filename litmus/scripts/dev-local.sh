#!/usr/bin/env bash
# scripts/dev-local.sh — Local development startup (no docker compose required).
#
# Usage (via Makefile):
#   make dev         — Auto-managed postgres, uv sync, migrate, seed, uvicorn --reload :8000
#   make dev-worker  — Queue worker in a separate terminal (run after make dev)
#   make dev-down    — Stop and remove the dev postgres container (litmus-dev-pg)
#
# Environment variables:
#   DATABASE_URL                     If set, the external postgres is used as-is.
#                                    If unset, a disposable postgres:16 container
#                                    named litmus-dev-pg is started automatically
#                                    and reused on subsequent calls.
#   LITMUS_EMAIL_DEEP_LINK_BASE_URL  BC6: email deep-link base URL.
#                                    Dev default: http://localhost:8000 (placeholder —
#                                    NOT suitable for production; spec §12 D-4).

set -euo pipefail

DEV_PG_NAME="litmus-dev-pg"
DEV_PG_PORT="${DEV_PG_PORT:-5432}"
DEV_PG_USER="${DEV_PG_USER:-litmus}"
DEV_PG_PASS="${DEV_PG_PASS:-litmus}"
DEV_PG_DB="${DEV_PG_DB:-litmus}"
_DEV_PG_URL="postgresql+psycopg://${DEV_PG_USER}:${DEV_PG_PASS}@localhost:${DEV_PG_PORT}/${DEV_PG_DB}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LITMUS_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# ---------------------------------------------------------------------------
# _ensure_pg: start or reuse the disposable dev postgres container.
# Exports DATABASE_URL if not already set.
# ---------------------------------------------------------------------------
_ensure_pg() {
    if [ -n "${DATABASE_URL:-}" ]; then
        echo "dev: DATABASE_URL set in environment — using external postgres."
        return
    fi

    # Reuse if already running
    if docker inspect --format='{{.State.Running}}' "$DEV_PG_NAME" 2>/dev/null | grep -q "^true$"; then
        echo "dev: container '$DEV_PG_NAME' already running — reusing."
        DATABASE_URL="$_DEV_PG_URL"
        export DATABASE_URL
        return
    fi

    # Remove stopped/crashed container before (re-)starting
    docker rm -f "$DEV_PG_NAME" 2>/dev/null || true

    echo "dev: starting postgres:16 container '$DEV_PG_NAME' on port ${DEV_PG_PORT}..."
    docker run -d \
        --name "$DEV_PG_NAME" \
        -e POSTGRES_USER="$DEV_PG_USER" \
        -e POSTGRES_PASSWORD="$DEV_PG_PASS" \
        -e POSTGRES_DB="$DEV_PG_DB" \
        -p "${DEV_PG_PORT}:5432" \
        postgres:16

    echo "dev: waiting for postgres to accept connections..."
    local i
    for i in $(seq 1 30); do
        if docker exec "$DEV_PG_NAME" pg_isready -U "$DEV_PG_USER" >/dev/null 2>&1; then
            echo "dev: postgres ready."
            break
        fi
        if [ "$i" -eq 30 ]; then
            echo "ERROR: postgres container '$DEV_PG_NAME' did not become ready in time." >&2
            exit 1
        fi
        sleep 1
    done

    DATABASE_URL="$_DEV_PG_URL"
    export DATABASE_URL
}

# ---------------------------------------------------------------------------
# _setup_bc6: ensure BC6 email deep-link base URL is configured.
# In dev mode a localhost placeholder is accepted; NOT for production.
# ---------------------------------------------------------------------------
_setup_bc6() {
    if [ -z "${LITMUS_EMAIL_DEEP_LINK_BASE_URL:-}" ]; then
        LITMUS_EMAIL_DEEP_LINK_BASE_URL="http://localhost:8000"
        export LITMUS_EMAIL_DEEP_LINK_BASE_URL
        echo "dev: LITMUS_EMAIL_DEEP_LINK_BASE_URL unset."
        echo "     Using dev placeholder: http://localhost:8000"
        echo "     Set a real URL before deploying (BC6, spec §12 D-4)."
    fi
}

# ---------------------------------------------------------------------------
# _dev: full local dev stack — sync deps, migrate, seed, uvicorn --reload
# ---------------------------------------------------------------------------
_dev() {
    cd "$LITMUS_ROOT"
    _ensure_pg
    _setup_bc6

    # Expose DATABASE_URL as LITMUS_DATABASE_URL so Settings() picks it up.
    export LITMUS_DATABASE_URL="$DATABASE_URL"

    echo "--- uv sync ---"
    uv sync

    echo "--- alembic upgrade head ---"
    uv run alembic upgrade head

    echo "--- seed synthetic standard (idempotent) ---"
    uv run python scripts/seed-synthetic-standard.py

    echo "--- uvicorn :8000 (--reload) ---"
    exec uv run uvicorn litmus.api.app:create_app \
        --factory \
        --host 0.0.0.0 \
        --port 8000 \
        --reload
}

# ---------------------------------------------------------------------------
# _dev_worker: start the queue worker (run in a separate terminal)
# ---------------------------------------------------------------------------
_dev_worker() {
    cd "$LITMUS_ROOT"
    _ensure_pg
    _setup_bc6

    export LITMUS_DATABASE_URL="$DATABASE_URL"

    echo "--- starting litmus worker ---"
    exec uv run python -m litmus.workers.runner_worker
}

# ---------------------------------------------------------------------------
# _dev_down: stop and remove the disposable dev postgres container
# ---------------------------------------------------------------------------
_dev_down() {
    if docker inspect "$DEV_PG_NAME" >/dev/null 2>&1; then
        echo "dev: stopping container '$DEV_PG_NAME'..."
        docker stop "$DEV_PG_NAME"
        docker rm "$DEV_PG_NAME"
        echo "dev: '$DEV_PG_NAME' removed."
    else
        echo "dev: container '$DEV_PG_NAME' not found (already down or never started)."
    fi
}

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
TARGET="${1:-dev}"
case "$TARGET" in
    dev)        _dev ;;
    dev-worker) _dev_worker ;;
    dev-down)   _dev_down ;;
    *)
        echo "Usage: $0 {dev|dev-worker|dev-down}" >&2
        exit 1
        ;;
esac
