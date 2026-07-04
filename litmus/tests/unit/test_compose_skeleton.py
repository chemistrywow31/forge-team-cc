"""Structural test for docker-compose.yml — docker-CLI-free (F4/S4 fix).

Uses yaml.safe_load only; no docker daemon, no subprocess, fully idempotent.
Mirrors the approach planned for M2-T04r's test_compose_worker.py.
"""

from __future__ import annotations

import pathlib
from typing import Any

import yaml

# Resolve relative to this file so the test is repo-root-relative-agnostic
COMPOSE_PATH = pathlib.Path(__file__).parents[2] / "docker-compose.yml"


def _load_compose() -> dict[str, Any]:
    with COMPOSE_PATH.open() as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict), "docker-compose.yml must be a YAML mapping"
    return data


def test_required_services_exist() -> None:
    """api, worker, and postgres services must all be declared."""
    services: dict[str, Any] = _load_compose().get("services", {})
    assert "api" in services, "api service missing from docker-compose.yml"
    assert "worker" in services, "worker service missing from docker-compose.yml"
    assert "postgres" in services, "postgres service missing from docker-compose.yml"


def test_postgres_uses_image_postgres_16() -> None:
    """postgres service must pin the postgres:16 image (BC1)."""
    services = _load_compose()["services"]
    image: str = services["postgres"].get("image", "")
    assert image == "postgres:16", f"Expected 'postgres:16', got {image!r}"


def test_named_volume_declared() -> None:
    """At least one named volume must be declared at the top level."""
    compose = _load_compose()
    volumes = compose.get("volumes", {})
    assert volumes, "No named volumes declared in docker-compose.yml"


def test_api_depends_on_postgres() -> None:
    """api service must declare a depends_on referencing postgres."""
    services = _load_compose()["services"]
    depends_on = services["api"].get("depends_on", {})
    # depends_on may be a list (short form) or a dict (long form with condition)
    if isinstance(depends_on, list):
        assert "postgres" in depends_on, "api.depends_on does not include postgres"
    else:
        assert "postgres" in depends_on, "api.depends_on does not include postgres"


def test_worker_depends_on_postgres() -> None:
    """worker service must declare a depends_on referencing postgres."""
    services = _load_compose()["services"]
    depends_on = services["worker"].get("depends_on", {})
    if isinstance(depends_on, list):
        assert "postgres" in depends_on, "worker.depends_on does not include postgres"
    else:
        assert "postgres" in depends_on, "worker.depends_on does not include postgres"
