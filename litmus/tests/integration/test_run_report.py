"""Integration tests — verdict-first Run-report SSR page (M4-T09r).

TC-M4-23 (R23): Run report renders per-non_negotiable-slice×dimension verdicts first
                 (paired conclusion + effect size + verdict stamp), then anomalies,
                 then the full matrix with the aggregate row last, collapsed, titled
                 "aggregate (navigation only, not the decision basis)".
                 Paired Δ is the sole comparison column; no two bare CIs without Δ.

TC-032   (R22): Report page exposes no abort control; abort is CLI-only.

TC-030   (R16): Cost figure (cumulative) is present on every Run report.

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.services.report_render'
(M4-T09 creates src/litmus/api/services/report_render.py,
src/litmus/web/templates/run_report.html, and src/litmus/api/routers/reports.py;
this file is the RED harness.)

Requirements: R23 (verdict-first layout, aggregate collapsed + labeled navigation-only);
              R22 (read-only report page — no abort control);
              R16 (cost figure always present on every report).
Source: spec-delta.md §R22 §R23 §R16; plan m4e-report-crossmodel.md M4-T09r.
Milestone: M4e.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T09 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.services.report_render'
# ---------------------------------------------------------------------------
from litmus.api.services.report_render import render_run_report  # RED anchor  # noqa: F401

# ---------------------------------------------------------------------------
# Deterministic fixture data — no DB writes, no network, rollback-free.
# The render service is a pure function: fixed input → deterministic HTML.
# ---------------------------------------------------------------------------

_VERDICT_ACCURACY = {
    "slice_name": "accuracy",
    "dimension": "accuracy",
    "is_non_negotiable": True,
    "verdict": "PASS",
    "paired_conclusion": "Δ=+0.05 (CI [0.02, 0.08], p=0.003)",
    "effect_size": "d=0.42",
    "verdict_stamp": "PASS ▲",
}
_VERDICT_COHERENCE = {
    "slice_name": "coherence",
    "dimension": "coherence",
    "is_non_negotiable": True,
    "verdict": "PASS",
    "paired_conclusion": "Δ=+0.03 (CI [0.01, 0.05], p=0.011)",
    "effect_size": "d=0.31",
    "verdict_stamp": "PASS ▲",
}
_ANOMALY_FLUENCY = {
    "slice_name": "fluency",
    "dimension": "fluency",
    "is_non_negotiable": False,
    "anomaly": True,
    "anomaly_note": "variance spike detected",
}
_AGGREGATE_ROW = {
    "slice_name": "aggregate",
    "dimension": "aggregate",
    "is_non_negotiable": False,
    "is_aggregate": True,
    "score": 0.88,
    "ci_lower": 0.84,
    "ci_upper": 0.92,
}

# Full result fixture: non_negotiable verdicts first, then anomalies, then matrix.
# The matrix list order (accuracy→coherence→fluency→aggregate) is the natural order;
# render_run_report must enforce aggregate-last regardless of input ordering.
_FIXTURE_RESULT = {
    "run_id": "run-fixture-m4t09r",
    "status": "completed",
    "cost_so_far": "0.073",
    "non_negotiable_verdicts": [_VERDICT_ACCURACY, _VERDICT_COHERENCE],
    "anomalies": [_ANOMALY_FLUENCY],
    "matrix": [_VERDICT_ACCURACY, _VERDICT_COHERENCE, _ANOMALY_FLUENCY, _AGGREGATE_ROW],
    "candidate_config_id": "cfg-candidate-01",
    "baseline_config_id": "cfg-baseline-01",
    "paired_delta": {
        "delta": 0.05,
        "ci_lower": 0.02,
        "ci_upper": 0.08,
        "significant": True,
    },
}


# ---------------------------------------------------------------------------
# TC-M4-23 — three-tier verdict-first layout (R23, §8.4)
# Tier ①: non_negotiable slice×dimension gate verdicts (conclusion + effect + stamp)
# Tier ②: general-dimension anomalies
# Tier ③: full matrix with aggregate collapsed + labeled navigation-only
# ---------------------------------------------------------------------------


def test_verdict_first_run_report() -> None:
    """Given a Run result with non_negotiable slice verdicts,
    When render_run_report is called,
    Then the per-slice verdict section (①) appears before the full matrix section (③).

    TC-M4-23 | R23 | spec §8.4 verdict-first layout | M4-T09r.
    R23 MUST: 'present per-non_negotiable-slice×dimension verdicts first'.
    """
    html = render_run_report(_FIXTURE_RESULT)
    assert isinstance(html, str), "render_run_report must return an HTML string"

    verdict_pos = html.find('data-section="verdicts"')
    matrix_pos = html.find('data-section="matrix"')
    assert verdict_pos != -1, (
        "Rendered report must contain a verdicts section "
        "(data-section='verdicts') per R23 verdict-first layout"
    )
    assert matrix_pos != -1, (
        "Rendered report must contain a matrix section "
        "(data-section='matrix') per R23"
    )
    assert verdict_pos < matrix_pos, (
        f"Verdict section (pos={verdict_pos}) must precede the matrix section "
        f"(pos={matrix_pos}) per R23 verdict-first layout (§8.4)"
    )


def test_non_negotiable_verdict_carries_conclusion_effect_size_stamp() -> None:
    """Given a non_negotiable slice verdict with paired conclusion, effect size, stamp,
    When render_run_report is called,
    Then each non_negotiable block exposes all three required elements in the HTML.

    TC-M4-23 | R23 | spec §8.4 '(paired conclusion + effect size + verdict stamp)' | M4-T09r.
    """
    html = render_run_report(_FIXTURE_RESULT)
    assert "data-verdict-conclusion" in html, (
        "Non-negotiable verdict block must carry data-verdict-conclusion "
        "(paired conclusion; R23 §8.4)"
    )
    assert "data-verdict-effect-size" in html, (
        "Non-negotiable verdict block must carry data-verdict-effect-size "
        "(effect size; R23 §8.4)"
    )
    assert "data-verdict-stamp" in html, (
        "Non-negotiable verdict block must carry data-verdict-stamp "
        "(verdict stamp; R23 §8.4)"
    )


def test_aggregate_row_is_last_collapsed_labeled_navigation_only() -> None:
    """Given a Run result with an aggregate row in the matrix,
    When render_run_report is called,
    Then: (a) aggregate row is last; (b) collapsed (<details>); (c) title says 'navigation only'.

    TC-M4-23 | R23 | spec §8.4 aggregate order + collapsed + label | M4-T09r.
    R23 MUST: 'aggregate row moved to the end, collapsed, titled
    "aggregate (navigation only, not the decision basis)"'.
    """
    html = render_run_report(_FIXTURE_RESULT)

    agg_pos = html.find('data-row="aggregate"')
    assert agg_pos != -1, (
        "Matrix must contain a row marked data-row='aggregate' (R23 aggregate-at-end)"
    )

    # All non-aggregate slice rows must precede the aggregate row in document order.
    for slice_name in ("accuracy", "coherence", "fluency"):
        slice_pos = html.find(f'data-row="{slice_name}"')
        assert slice_pos != -1, (
            f"Matrix must include data-row='{slice_name}' (R23 full matrix present)"
        )
        assert slice_pos < agg_pos, (
            f"Slice row '{slice_name}' (pos={slice_pos}) must precede "
            f"aggregate row (pos={agg_pos}) per R23 aggregate-at-end rule (§8.4)"
        )

    # Aggregate must be rendered collapsed — wrapped in or containing a <details> element.
    context = html[max(0, agg_pos - 300) : agg_pos + 200]
    assert "<details" in context, (
        "Aggregate row must be wrapped in a <details> element (collapsed per R23 §8.4)"
    )

    # Aggregate title must contain the 'navigation only' phrase.
    agg_block = html[agg_pos : agg_pos + 600]
    assert re.search(r"navigation.only", agg_block, re.IGNORECASE), (
        "Aggregate row title must contain 'navigation only' "
        "(R23: 'aggregate (navigation only, not the decision basis)')"
    )


def test_paired_delta_column_is_sole_comparison() -> None:
    """Given two configs compared side-by-side (candidate vs baseline) with a Δ fixture,
    When render_run_report is called,
    Then a paired-Δ column is present and no two bare CI columns exist without Δ.

    TC-M4-23 | R23/R14 | spec §8.4 + §5.2 paired-Δ-only comparison | M4-T09r.
    Non-negotiable: 'paired Δ+CI+significance as the SOLE comparison column;
    two bare CIs adjacent without a Δ column is forbidden'.
    """
    html = render_run_report(_FIXTURE_RESULT)

    assert 'data-col="paired-delta"' in html, (
        "Report must include a paired-Δ column (data-col='paired-delta') "
        "per §8.4 + §5.2 non-negotiable"
    )

    # Structural invariant: bare CI columns (ci-lower + ci-upper) without a Δ
    # column is the forbidden pattern per §5.2 / §8.4.
    has_bare_ci_lower = 'data-col="ci-lower"' in html
    has_bare_ci_upper = 'data-col="ci-upper"' in html
    has_paired_delta = 'data-col="paired-delta"' in html
    if has_bare_ci_lower and has_bare_ci_upper:
        assert has_paired_delta, (
            "Two bare CI columns (ci-lower + ci-upper) must NOT appear without "
            "an accompanying paired-delta column — forbidden pattern per §5.2 §8.4"
        )


# ---------------------------------------------------------------------------
# TC-032 — no abort control on report page (R22)
# ---------------------------------------------------------------------------


def test_no_abort_control_on_report_page() -> None:
    """Given a running Run shown on a report page,
    When render_run_report is called,
    Then the rendered HTML contains no abort button, form action, or link control.

    TC-032 | R22 | spec-delta §R22 'mid-run abort MUST be a CLI action,
    absent from report pages' | M4-T09r.
    """
    running_result = {**_FIXTURE_RESULT, "status": "running"}
    html = render_run_report(running_result)

    for pattern in (r"abort", r"cancel.run", r"stop.run"):
        match = re.search(pattern, html, re.IGNORECASE)
        assert match is None, (
            f"Report page must NOT contain abort controls "
            f"(found pattern {pattern!r} in rendered HTML); abort is CLI-only per R22"
        )


# ---------------------------------------------------------------------------
# TC-030 — cost figure present on every run report (R16)
# ---------------------------------------------------------------------------


def test_cost_figure_always_present_on_run_report() -> None:
    """Given any Run report result,
    When render_run_report is called,
    Then a cost figure (cumulative cost_so_far) is present in the rendered HTML.

    TC-030 | R16 | spec-delta §R16 'surface cumulative cost on every report' | M4-T09r.
    """
    html = render_run_report(_FIXTURE_RESULT)
    has_cost = "data-cost" in html or "cost_so_far" in html
    assert has_cost, (
        "Run report must expose a cumulative cost figure via data-cost attribute "
        "or cost_so_far element (R16 'cost always visible on every report')"
    )
