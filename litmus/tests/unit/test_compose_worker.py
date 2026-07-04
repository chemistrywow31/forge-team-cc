"""Structural test — docker-compose.yml worker service finalization — M2-T04r.

Uses yaml.safe_load only; no docker daemon, no subprocess, fully idempotent.
Extends the pattern from test_compose_skeleton.py with assertions specific to
the M2-T04 worker/queue finalization scope (plan/m2-runner-adapters.md step 3).

Assertions:
  (a) worker service exists with command/entrypoint referencing runner_worker.
  (b) api and postgres services co-declared alongside worker.
  (c) An FS artifacts volume is declared at the top level and mounted in the
      worker service — required by M2-T04 finalization (BC8, roadmap §6).

Correct failure reason (RED) for assertion (c):
    AssertionError: no FS artifacts volume declared (compose worker section not finalized)

No test-cases.md rows added per plan/m2-runner-adapters.md (M2 infra guard, no owned R).
Milestone: M2 (plan/m2-runner-adapters.md task M2-T04r step 3).
"""

from __future__ import annotations

import pathlib
from typing import Any

import yaml

COMPOSE_PATH = pathlib.Path(__file__).parents[2] / "docker-compose.yml"


def _load_compose() -> dict[str, Any]:
    with COMPOSE_PATH.open() as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict), "docker-compose.yml must be a YAML mapping"
    return data


# ---------------------------------------------------------------------------
# Test (a) — worker command/entrypoint references runner_worker
# ---------------------------------------------------------------------------


def test_worker_command_references_runner_worker() -> None:
    """Given docker-compose.yml,
    When the worker service section is inspected,
    Then its command or entrypoint contains the string 'runner_worker'.

    plan/m2-runner-adapters.md M2-T04r step 3 (command assertion).
    """
    services: dict[str, Any] = _load_compose().get("services", {})
    assert "worker" in services, "worker service must be declared in docker-compose.yml"

    worker = services["worker"]
    command = worker.get("command", [])
    entrypoint = worker.get("entrypoint", [])

    # Normalise to string for substring check
    command_str = " ".join(command) if isinstance(command, list) else str(command)
    entrypoint_str = (
        " ".join(entrypoint) if isinstance(entrypoint, list) else str(entrypoint)
    )
    combined = command_str + " " + entrypoint_str

    assert "runner_worker" in combined, (
        f"worker command/entrypoint must reference 'runner_worker'; "
        f"got command={command!r}, entrypoint={entrypoint!r}"
    )


# ---------------------------------------------------------------------------
# Test (b) — api, worker, postgres all co-declared
# ---------------------------------------------------------------------------


def test_api_worker_postgres_services_all_declared() -> None:
    """Given docker-compose.yml,
    When the services map is inspected,
    Then api, worker, and postgres are all present.

    plan/m2-runner-adapters.md M2-T04r step 3 (services co-existence assertion).
    """
    services: dict[str, Any] = _load_compose().get("services", {})
    for name in ("api", "worker", "postgres"):
        assert name in services, (
            f"'{name}' service missing from docker-compose.yml; "
            f"worker, api, and postgres must be co-declared (M2-T04 finalization)"
        )


# ---------------------------------------------------------------------------
# Test (c) — FS artifacts volume declared + mounted in worker  [RED]
# ---------------------------------------------------------------------------


def test_worker_has_fs_artifacts_volume() -> None:
    """Given docker-compose.yml finalized by M2-T04,
    When the top-level volumes and worker service are inspected,
    Then a named FS artifacts volume is declared at the top level AND
    the worker service mounts it (BC8, roadmap §6 worker/queue finalization).

    This assertion is RED until M2-T04 adds the FS volume to docker-compose.yml.
    plan/m2-runner-adapters.md M2-T04r step 3 / M2-T04 step 3.
    """
    compose = _load_compose()
    top_volumes: dict[str, Any] = compose.get("volumes", {})

    # An FS artifacts volume must exist alongside pg_data
    artifacts_volume_names = [
        v for v in top_volumes if "artifact" in v.lower() or "fs" in v.lower()
    ]
    assert artifacts_volume_names, (
        f"An FS artifacts named volume must be declared at the compose top level "
        f"for Run artifact storage (BC8 / roadmap §6); "
        f"found only: {list(top_volumes.keys())}"
    )

    # The worker service must mount it
    worker_volumes: list[Any] = (
        compose.get("services", {}).get("worker", {}).get("volumes", [])
    )
    assert worker_volumes, (
        "worker service must declare at least one volume mount "
        "for the FS artifacts store (M2-T04 finalization)"
    )
    vol_str = " ".join(str(v) for v in worker_volumes)
    artifact_vol_name = artifacts_volume_names[0]
    assert artifact_vol_name in vol_str, (
        f"worker.volumes must mount the FS artifacts volume '{artifact_vol_name}'; "
        f"worker.volumes={worker_volumes!r}"
    )
