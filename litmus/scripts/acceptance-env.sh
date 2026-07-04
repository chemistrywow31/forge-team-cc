#!/usr/bin/env bash
# acceptance-env.sh — acceptance environment bootstrap (M5-T10, BC5/BC6).
#
# Usage:
#   ./scripts/acceptance-env.sh [--check | --down]
#
#   --check   Validate config/env without mutating state (idempotent).
#             Reports the required env schema and exits 0 if BC6 is satisfied,
#             non-zero if the email deep-link precondition is missing.
#
#   --down    Tear down the acceptance stack (docker compose down).
#
#   (no flag) Full bootstrap: compose up api+worker+postgres, migrate,
#             seed synthetic standard.
#
# BC6 (spec §12 D-4): LITMUS_EMAIL_DEEP_LINK_BASE_URL must be set before
# deployment — email deep-link is the minimum notification channel and a
# hard deployment precondition, not optional.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LITMUS_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# ---------------------------------------------------------------------------
# --check mode: validate env schema without any state mutation (idempotent)
# ---------------------------------------------------------------------------
_check_mode() {
    echo "=== acceptance-env --check: required env schema ==="
    echo ""
    echo "Required environment variables:"
    echo "  LITMUS_EMAIL_DEEP_LINK_BASE_URL  BC6: email deep-link base URL (deployment precondition)"
    echo "  DATABASE_URL                      PostgreSQL 16 connection string (has default)"
    echo ""

    local errors=0

    if [ -z "${LITMUS_EMAIL_DEEP_LINK_BASE_URL:-}" ]; then
        echo "MISSING: LITMUS_EMAIL_DEEP_LINK_BASE_URL"
        echo "         BC6: email deep-link is a deployment precondition, not optional."
        errors=$((errors + 1))
    else
        echo "OK:      LITMUS_EMAIL_DEEP_LINK_BASE_URL is set"
    fi

    if [ -z "${DATABASE_URL:-}" ]; then
        echo "WARNING: DATABASE_URL is not set (default will be used)"
    else
        echo "OK:      DATABASE_URL is set"
    fi

    echo ""
    if [ "$errors" -gt 0 ]; then
        echo "FAIL: $errors required env var(s) missing."
        echo "      Set LITMUS_EMAIL_DEEP_LINK_BASE_URL before deploying the acceptance stack."
        exit 1
    fi

    echo "OK: all required env vars present."
    echo "    Run without --check to bootstrap the acceptance stack."
    exit 0
}

# ---------------------------------------------------------------------------
# --down mode: tear down the acceptance stack
# ---------------------------------------------------------------------------
_teardown() {
    echo "=== acceptance-env --down: tearing down acceptance stack ==="
    cd "$LITMUS_ROOT"
    docker compose down
    echo "=== acceptance stack torn down ==="
}

# ---------------------------------------------------------------------------
# Full bootstrap mode (no flag)
# ---------------------------------------------------------------------------
_bootstrap() {
    echo "=== acceptance-env: full acceptance stack bootstrap ==="

    # BC6 precondition: must be set before starting the stack
    if [ -z "${LITMUS_EMAIL_DEEP_LINK_BASE_URL:-}" ]; then
        echo "ERROR: LITMUS_EMAIL_DEEP_LINK_BASE_URL is not set."
        echo "BC6: email deep-link is a deployment precondition, not optional (spec §12 D-4)."
        echo "Set LITMUS_EMAIL_DEEP_LINK_BASE_URL=<base-url> and retry."
        exit 1
    fi

    # DATABASE_URL default for local acceptance environment
    DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://litmus:changeme@localhost:5432/litmus}"
    export DATABASE_URL LITMUS_EMAIL_DEEP_LINK_BASE_URL

    cd "$LITMUS_ROOT"

    echo "--- Step 1: compose up (api + worker + postgres) ---"
    docker compose up -d --build

    echo "--- Step 2: wait for postgres to be healthy ---"
    # Brief wait for healthcheck to cycle
    for i in $(seq 1 12); do
        if docker compose exec postgres pg_isready -U "${POSTGRES_USER:-litmus}" >/dev/null 2>&1; then
            echo "postgres is healthy"
            break
        fi
        echo "  waiting for postgres... ($i/12)"
        sleep 5
    done

    echo "--- Step 3: run migrations ---"
    docker compose run --rm migrate

    echo "--- Step 4: seed synthetic standard ---"
    docker compose run --rm \
        -e DATABASE_URL="$DATABASE_URL" \
        -e LITMUS_EMAIL_DEEP_LINK_BASE_URL="$LITMUS_EMAIL_DEEP_LINK_BASE_URL" \
        api python -m litmus.golden.seed

    echo ""
    echo "=== acceptance stack is up ==="
    echo "    API:       http://localhost:${API_PORT:-8000}"
    echo "    Tear down: $0 --down"
}

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
case "${1:-}" in
    --check)
        _check_mode
        ;;
    --down)
        _teardown
        ;;
    "")
        _bootstrap
        ;;
    *)
        echo "Usage: $0 [--check | --down]"
        exit 1
        ;;
esac
