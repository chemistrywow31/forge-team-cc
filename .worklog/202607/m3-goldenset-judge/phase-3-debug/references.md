# References

- `litmus/src/litmus/db/migrations/versions/m3a_golden_set.py` — implementer's migration (uncommitted)
- `litmus/tests/integration/test_db_constraints.py` — M1-T02 oracle (module fixture runs `alembic upgrade head`)
- `litmus/tests/unit/test_golden_schema.py` — M3-T01r unit test oracle
- `litmus/tests/unit/test_provenance.py` — M3-T01r unit test oracle
- SQLAlchemy 2.0.51 source: `.venv/lib/python3.12/site-packages/sqlalchemy/dialects/postgresql/named_types.py`
  — `EnumGenerator.visit_enum` (line 181), `_check_for_name_in_memos` (line 84), `ENUM.__init__` `create_type` param (line 274–311)
- `litmus/src/litmus/db/models.py` — ORM models, GoldenSet/GoldenItem added by implementer (uncommitted)
- `litmus/tests/conftest.py` — session-scoped `pg_url` / `pg_container` fixtures
- `litmus/tests/integration/conftest.py` — integration-only DOCKER_HOST auto-detection
- git commit `53a3b03` — last committed state (M3-T01r RED tests only; implementer work is uncommitted)
