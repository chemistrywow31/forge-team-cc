"""Shared pytest fixtures for the litmus test suite."""

from collections.abc import Generator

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
