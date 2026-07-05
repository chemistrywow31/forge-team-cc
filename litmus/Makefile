.PHONY: bootstrap migrate seed run-api run-worker test dev dev-worker dev-down

bootstrap:
	bash scripts/dev-bootstrap.sh

migrate:
	bash scripts/migrate.sh

seed:
	@echo "seed: synthetic standard seed ships in M3 (roadmap §6 Q2)."

run-api:
	bash scripts/run-api.sh

run-worker:
	bash scripts/run-worker.sh

test:
	uv run pytest

## Local development — no docker compose needed
# make dev         Auto-managed postgres (or DATABASE_URL env), uv sync,
#                  alembic upgrade head, seed synthetic standard (idempotent),
#                  uvicorn --reload on :8000.  Ctrl-C to stop the server.
# make dev-worker  Start the queue worker in a separate terminal.
# make dev-down    Stop and remove the dev postgres container (litmus-dev-pg).
dev:
	bash scripts/dev-local.sh dev

dev-worker:
	bash scripts/dev-local.sh dev-worker

dev-down:
	bash scripts/dev-local.sh dev-down
