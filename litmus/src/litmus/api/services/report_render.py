"""Run-report render service (M4-T09, R23, R22, R16).

Public API
----------
render_run_report(result) -> str
    Pure function: takes a run result dict, returns verdict-first SSR HTML.
    Sections (R23 §8.4):
      ① per-non_negotiable-slice×dimension verdicts (paired conclusion + effect + stamp)
      ② general-dimension anomalies
      ③ full matrix — aggregate row last, collapsed, labeled navigation-only
    Paired Δ is the sole comparison column; two bare CIs without Δ is forbidden (§5.2).
    No abort/cancel/stop controls (R22).
    Cost figure always present (R16).

Requirements: R23 (verdict-first layout), R22 (read-only report page),
              R16 (cost figure always present).
Source: spec-delta.md §R22 §R23 §R16; design.md §"Approach" SSR Jinja/htmx;
plan m4e-report-crossmodel.md M4-T09.
Milestone: M4e.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

# Templates live in web/templates/ (shared with other SSR pages).
_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "web" / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


def render_run_report(result: dict[str, Any]) -> str:
    """Render a verdict-first Run-report HTML page from a result dict.

    Layout order (R23, §8.4):
      ① Non-negotiable per-slice×dimension verdicts: each block carries
         data-verdict-conclusion, data-verdict-effect-size, data-verdict-stamp.
      ② General-dimension anomalies (is_non_negotiable=False, anomaly=True).
      ③ Full matrix table — non-aggregate rows first, aggregate row last,
         wrapped in a <details> element, titled
         "aggregate (navigation only, not the decision basis)".

    Comparison discipline (§5.2):
      The paired-delta column (data-col="paired-delta") is the SOLE comparison
      column.  Bare CI columns (ci-lower / ci-upper) without a paired-delta
      column are forbidden.  This service never emits bare CI columns.

    Read-only contract (R22):
      No abort, cancel, or stop controls are rendered, regardless of
      result["status"].

    Cost visibility (R16):
      A data-cost attribute carrying cost_so_far is present on every render.

    Args:
        result: Dict with keys:
            run_id          (str)  — identifies the run.
            status          (str)  — "completed" | "running" | …
            cost_so_far     (str)  — cumulative cost figure (R16).
            non_negotiable_verdicts (list[dict]) — Tier ① verdict dicts;
                each dict must carry paired_conclusion, effect_size,
                verdict_stamp.
            anomalies       (list[dict]) — Tier ② anomaly dicts.
            matrix          (list[dict]) — all rows; aggregate rows carry
                is_aggregate=True.  Order is enforced by this function:
                non-aggregate rows first, aggregate last regardless of input.
            paired_delta    (dict | None) — {delta, ci_lower, ci_upper,
                significant}; the sole comparison payload (§5.2).

    Returns:
        Rendered HTML string.
    """
    matrix: list[dict[str, Any]] = result.get("matrix", [])
    non_agg: list[dict[str, Any]] = [
        row for row in matrix if not row.get("is_aggregate", False)
    ]
    agg_rows: list[dict[str, Any]] = [
        row for row in matrix if row.get("is_aggregate", False)
    ]

    tmpl = _JINJA_ENV.get_template("run_report.html")
    return tmpl.render(
        result=result,
        non_agg=non_agg,
        agg_rows=agg_rows,
    )
