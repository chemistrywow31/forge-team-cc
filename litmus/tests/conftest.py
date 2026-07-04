"""Shared pytest fixtures for the litmus test suite.

Docker-socket auto-detect (macOS Docker Desktop) lives here so it applies to
both tests/unit/ and tests/integration/ without duplication.  The integration-
level conftest.py that previously carried this logic is intentionally additive
and does not repeat it.
"""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

# ---------------------------------------------------------------------------
# macOS Docker Desktop socket auto-detect
# Runs at import time (module level) so it fires before any testcontainers
# fixture initialises, regardless of which sub-tree pytest collects first.
# Respects explicit DOCKER_HOST overrides (CI / user-set).
# ---------------------------------------------------------------------------
if not os.environ.get("DOCKER_HOST"):
    _mac_sock = Path.home() / ".docker" / "run" / "docker.sock"
    if _mac_sock.exists():
        os.environ["DOCKER_HOST"] = f"unix://{_mac_sock}"

import pytest
from testcontainers.postgres import PostgresContainer


@pytest.fixture(scope="session")
def pg_container() -> Generator[PostgresContainer, None, None]:
    """Ephemeral PostgreSQL 16 container, session-scoped, torn down after the suite."""
    with PostgresContainer(image="postgres:16", driver="psycopg") as pg:
        yield pg


@pytest.fixture(scope="session")
def pg_url(pg_container: PostgresContainer) -> str:
    """Connection URL for the ephemeral Postgres instance."""
    return pg_container.get_connection_url()
