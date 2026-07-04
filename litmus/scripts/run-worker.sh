#!/usr/bin/env bash
set -euo pipefail

# Launch the queue-consumer worker process.
# Worker entry finalised in M2 (roadmap §6); skeleton references the expected module.
exec uv run python -m litmus.workers.runner_worker
