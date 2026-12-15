---
name: stack-python
description: Python conventions — uv, ruff, mypy, pytest fixtures, fast targeted verify. Use for any Python task.
---
# Python

## Toolchain (match repo; defaults for greenfield)
- `uv` for env + deps (`uv run`, `uv add`); `pyproject.toml` as single config home; `ruff`
  for lint + format; `mypy` or `pyright` on public signatures and boundaries.
- Types on public signatures; `dataclasses` / `pydantic` at I/O boundaries; `Protocol`
  over `ABC` for structural interfaces.
- Errors: specific exceptions raised close to cause; no bare `except:`; context managers
  for external resources.
- Structure: match repo (`src/{pkg}` if used); no import-time side effects; avoid mutable
  default arguments; don't block async loops with sync I/O.

## Testing & Verify (`pytest`)
- Fixtures over `setUp` classes; use `tmp_path`, `monkeypatch`, `capsys`; parametrize for
  focused main-flow + failure-path cases; fake network/clock/fs outside `tmp_path`.
- Fast targeted verify: `uv run pytest {file} -x -q` · `uv run ruff check {files}` ·
  `uv run mypy {files}` (match the repo's active runner if not `uv`).
