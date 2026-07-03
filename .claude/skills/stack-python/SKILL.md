---
name: stack-python
description: Python conventions — uv, ruff, mypy strictness, pytest fixtures. Use for any Python task.
---
# Python

## Toolchain (match repo; these are defaults for greenfield)
- uv for env+deps (`uv run`, `uv add`); pyproject.toml single config
  home; ruff for lint+format (line length per repo); mypy (or pyright)
  with `strict = true` on new modules, graded on legacy.
- Types on every public signature; dataclasses/pydantic at boundaries
  (pydantic if repo validates I/O); Protocol over ABC for interfaces.
- Errors: specific exceptions, raised close to cause; no bare `except:`;
  context managers for resources.
- Structure: src-layout (`src/{pkg}`) if repo uses it; no import-time
  side effects; `if __name__ == "__main__"` entry only in cli modules.

## Testing (pytest)
- Fixtures over setUp classes; `tmp_path`, `monkeypatch`, `capsys` over
  hand-rolled equivalents; parametrize for tables:
  `@pytest.mark.parametrize("given,expect", [...])`.
- No real network/clock/fs outside tmp_path — inject or fake; freezegun/
  fake clocks per repo habit.
- Verify: `uv run pytest {file} -x -q` · `uv run ruff check . && uv run
  ruff format --check .` · `uv run mypy {pkg}`.

## Local-model guardrails
- Mutable default args are bugs (`def f(x, acc=[])` — never).
- Async: don't mix sync sleeps/IO into async paths; `asyncio.run` once
  at the edge.
references/: pytest-recipes.md, typing-cheatsheet.md
