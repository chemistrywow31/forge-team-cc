"""FastAPI application factory — no import-time side effects (stack-python rule).

Public API:
  create_app(database_url=None) -> FastAPI

Usage:
  # production (reads LITMUS_DATABASE_URL env var)
  app = create_app()

  # tests / CLI integration
  app = create_app(database_url="postgresql+psycopg://...")
"""

from __future__ import annotations

from fastapi import FastAPI

from litmus.api.routers import init_engine, router
from litmus.api.routers.approvals import router as approvals_router
from litmus.api.routers.baseline import router as baseline_router
from litmus.api.routers.changesets import router as changesets_router
from litmus.api.routers.receipts import router as receipts_router
from litmus.web.disagreement import router as disagreement_router
from litmus.web.label_form import router as label_form_router


def create_app(database_url: str | None = None) -> FastAPI:
    """Build and return the FastAPI application.

    Args:
        database_url: Postgres DSN.  When ``None``, reads ``LITMUS_DATABASE_URL``
                      from the environment (via ``litmus.config.Settings``).

    Side effects are deferred to this call (engine creation, router include).
    No module-level code connects to the database.
    """
    from litmus.config import Settings

    url = database_url or Settings().database_url
    init_engine(url)

    app = FastAPI(
        title="Litmus",
        version="0.1.0",
        description="Litmus evaluation governance API — §8.6 M2 receipt guard",
    )
    # M2 routers registered first so guard endpoints take precedence over M1 stubs
    app.include_router(approvals_router)
    app.include_router(receipts_router)
    # M1 stubs (kept for backward-compat; new routes shadow where paths overlap)
    app.include_router(router)
    app.include_router(baseline_router)
    # M4-T04: trigger matrix + regression dispatch (R13, R16)
    app.include_router(changesets_router)
    # M3-T09: disagreement queue (post-batch-close, κ-ordered, R24) — before label_form
    # so the more-specific /disagreement path is registered first.
    app.include_router(disagreement_router)
    # M3-T07: SSR label form (signed-capability access, R24)
    app.include_router(label_form_router)
    return app
