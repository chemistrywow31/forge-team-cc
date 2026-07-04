"""Runner core: execute_run() — thin <300 line evaluation loop.

execute_run() iterates over a list of items, sends each through a provider
adapter, and persists one RunResult row per item (cost + latency).  On per-item
provider errors a partial-failure RunResult is recorded; the run itself
continues and does not propagate the exception.

The fingerprint of the run configuration is stamped onto Run.fingerprint via
the M2-T01 fingerprint() function when config_components is supplied.

Design: BC2/BC8 — thin runner core behind a Provider Adapter layer.
No live provider calls appear here; adapters are injected (or monkeypatched
in tests) so this module stays hermetic and idempotent.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from litmus.db.models import Run, RunResult
from litmus.runner.adapters.anthropic import AnthropicAdapter
from litmus.runner.fingerprint import fingerprint as _fingerprint


def execute_run(
    session: Session,
    run_id: uuid.UUID,
    items: list[dict[str, Any]],
    config_components: dict[str, Any] | None = None,
    adapter_params: dict[str, Any] | None = None,
) -> None:
    """Execute a Run over *items*, persisting one RunResult per item.

    The caller owns session commit / rollback.  This function flushes
    within the session so results are visible to subsequent queries in the
    same transaction without an explicit commit.

    Args:
        session: Active SQLAlchemy session.
        run_id: UUID of the Run row to execute (must exist).
        items: Sequence of item dicts, each with ``id`` (UUID) and ``prompt``
            (str).
        config_components: Optional mapping of the 7 §3 components used to
            stamp ``run.fingerprint`` via M2-T01 ``fingerprint()``.  When
            omitted, the fingerprint column is left unchanged.
        adapter_params: Optional params forwarded verbatim to
            ``adapter.complete()``.  Defaults to empty dict.

    Raises:
        ValueError: If the Run row is not found in the session.
    """
    run = session.get(Run, run_id)
    if run is None:
        raise ValueError(f"Run {run_id!r} not found")

    if config_components is not None:
        run.fingerprint = _fingerprint(config_components)

    run.status = "running"
    session.flush()

    params: dict[str, Any] = adapter_params or {}

    # AnthropicAdapter is imported at module level so tests can monkeypatch it.
    adapter = AnthropicAdapter()
    total_cost = Decimal("0")

    for item in items:
        item_id: uuid.UUID | None = item.get("id")  # type: ignore[assignment]
        prompt: str = str(item.get("prompt", ""))

        try:
            result = adapter.complete(prompt=prompt, params=params)
            cost = (
                result.cost
                if isinstance(result.cost, Decimal)
                else Decimal(str(result.cost))
            )
            rr = RunResult(
                id=uuid.uuid4(),
                run_id=run_id,
                item_id=item_id,
                verdict="pass",
                reasoning=result.text,
                cost=cost,
                latency=Decimal(str(result.latency_ms)),
            )
            total_cost += cost
        except Exception as exc:
            rr = RunResult(
                id=uuid.uuid4(),
                run_id=run_id,
                item_id=item_id,
                verdict="error",
                reasoning=str(exc),
                cost=Decimal("0"),
                latency=None,
            )

        session.add(rr)

    run.cost_so_far = (run.cost_so_far or Decimal("0")) + total_cost
    run.status = "completed"
    session.flush()
