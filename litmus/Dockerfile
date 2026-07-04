# syntax=docker/dockerfile:1
#
# Multi-stage image shared by api and worker services (differ only by CMD).
# Stage 1 — builder: install deps via uv
# Stage 2 — runtime: slim image with only the virtualenv + source
#
# Skeleton (M1-T06); finals land M2 (worker CMD, SIGTERM handler, etc.)

# ── Stage 1: builder ────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Dependency spec first — maximise layer cache hits
COPY pyproject.toml uv.lock ./

# Sync runtime deps only (no dev group, project not yet installed)
RUN uv sync --frozen --no-dev --no-install-project

# Copy source and install the project itself
# README.md is excluded from the build context (*.md in .dockerignore) but
# pyproject.toml references it; create a placeholder so uv_build can read it.
COPY src/ src/
RUN touch README.md
RUN uv sync --frozen --no-dev

# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

WORKDIR /app

# Bring in the virtualenv and the installed source from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
# alembic.ini is needed by the migrate one-shot service
COPY alembic.ini ./

# Activate venv via PATH (no shell activation needed)
ENV PATH="/app/.venv/bin:$PATH"

# Default CMD: api process (override in compose/k8s for worker)
CMD ["uvicorn", "litmus.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

# Worker override CMD (finalized M2):
# CMD ["python", "-m", "litmus.workers.runner_worker"]
