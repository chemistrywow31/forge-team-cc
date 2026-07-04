.PHONY: bootstrap migrate seed run-api run-worker test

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
