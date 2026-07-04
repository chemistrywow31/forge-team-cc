"""Integration-test infrastructure: Docker host auto-detection for macOS Docker Desktop.

On macOS, Docker Desktop exposes its socket at ~/.docker/run/docker.sock rather than
the default /var/run/docker.sock that the docker-py client expects.  Set DOCKER_HOST
before any testcontainers fixture initialises so the pg_container session fixture
(defined in the root conftest.py) can connect.

This file is additive: it does not modify the root conftest.py.
"""

from __future__ import annotations

import os
from pathlib import Path

# Auto-detect macOS Docker Desktop socket only if the caller has not already
# set DOCKER_HOST explicitly (respects CI / explicit overrides).
if not os.environ.get("DOCKER_HOST"):
    _mac_docker_sock = Path.home() / ".docker" / "run" / "docker.sock"
    if _mac_docker_sock.exists():
        os.environ["DOCKER_HOST"] = f"unix://{_mac_docker_sock}"
