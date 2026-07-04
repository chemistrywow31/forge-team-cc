"""Integration tests — direction-split replay report SSR page (M5-T04r).

TC-R17-3 (R17, §8.4, DoD 4): The replay report page leads with a
         direction-split first screen (PASS→FAIL / FAIL→PASS as separate columns,
         each with count + base), followed by per-slice flip distribution, and
         exposes a drill-down path: rate → case list → single-case old/new
         verdict + reasoning side-by-side (read-only).
         Drill row: TC-044 (U5).

RED state — collection fails with:
    ImportError: cannot import name 'render_replay_report' from
    'litmus.api.services.report_render'
(M5-T04 creates render_replay_report in report_render.py,
src/litmus/web/templates/replay_report.html, and the
GET /replay/{version_id}/case/{case_id} fragment route in routers/replay.py;
this file is the RED harness.)

Requirements: R17 (§8.4 direction-split first screen + per-slice distribution
              + drill-down old/new verdict+reasoning side-by-side),
              R22 (read-only page — no write/abort controls).
Source: spec-delta.md §R17 §R22; plan m5b-replay.md M5-T04r.
Author: test-engineer, M5-T04r 2026-07-05.
Milestone: M5.
"""

from __future__ import annotations

import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# RED anchor — render_replay_report does not exist until M5-T04 adds it to
# report_render.py.  This import fails at collection time with:
#   ImportError: cannot import name 'render_replay_report' from
#   'litmus.api.services.report_render'
# ALL tests in this module fail for the right reason (function/template absent,
# not a test defect).
# ---------------------------------------------------------------------------
from litmus.api.routers.replay import router as replay_router  # noqa: F401
from litmus.api.services.report_render import (  # RED anchor  # noqa: F401
    render_replay_report,
)

# ---------------------------------------------------------------------------
# Deterministic replay-report fixture — no DB writes, no network, rollback-free.
# Aligns with the scored-sample fixture from test_replay.py:
#   PASS→FAIL: 4 items, base 6   (slice_a: 4, slice_b: 0)
#   FAIL→PASS: 3 items, base 4   (slice_a: 1, slice_b: 2)
#   Two cases supplied for the drill-down assertions.
# ---------------------------------------------------------------------------

_FIXTURE_VERSION_ID = "00000000-0000-0000-0000-000000000001"

_FIXTURE_REPORT: dict = {
    "version_id": _FIXTURE_VERSION_ID,
    "window_days": 30,
    "flip_rate": 0.70,
    "pass_to_fail_count": 4,
    "pass_to_fail_base": 6,
    "fail_to_pass_count": 3,
    "fail_to_pass_base": 4,
    "flip_distribution": {
        "slice_a": {"pass_to_fail": 4, "fail_to_pass": 1},
        "slice_b": {"pass_to_fail": 0, "fail_to_pass": 2},
    },
    "cases": [
        {
            "case_id": "case-001",
            "slice": "slice_a",
            "old_verdict": "PASS",
            "new_verdict": "FAIL",
            "old_reasoning": "Met rubric under old standard.",
            "new_reasoning": "Fails rubric dimension A under new standard.",
        },
        {
            "case_id": "case-002",
            "slice": "slice_b",
            "old_verdict": "FAIL",
            "new_verdict": "PASS",
            "old_reasoning": "Did not meet rubric under old standard.",
            "new_reasoning": "Passes rubric dimension B under new standard.",
        },
    ],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_replay_app() -> FastAPI:
    """Minimal FastAPI app — only the replay router mounted for isolation."""
    app = FastAPI()
    app.include_router(replay_router)
    return app


# ---------------------------------------------------------------------------
# Direction-split first screen (spec §8.4):
#   PASS→FAIL and FAIL→PASS must appear as separate columns, each carrying
#   count + base.  "Separate" means distinct data-direction markers, not a
#   merged aggregate cell.
# ---------------------------------------------------------------------------


def test_direction_split_first_screen_has_pass_to_fail_column() -> None:
    """Given a replay report with 4 PASS→FAIL flips,
    When render_replay_report is called,
    Then the first screen has a PASS→FAIL direction column
    (data-direction='pass-to-fail').

    TC-R17-3 | R17 §8.4 'PASS→FAIL 變嚴' | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert isinstance(html, str), "render_replay_report must return an HTML string"
    assert 'data-direction="pass-to-fail"' in html, (
        "First screen must include a separate PASS→FAIL direction column "
        "(data-direction='pass-to-fail') per spec §8.4 direction split"
    )


def test_direction_split_first_screen_has_fail_to_pass_column() -> None:
    """Given a replay report with 3 FAIL→PASS flips,
    When render_replay_report is called,
    Then the first screen has a FAIL→PASS direction column
    (data-direction='fail-to-pass').

    TC-R17-3 | R17 §8.4 'FAIL→PASS 放行' | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-direction="fail-to-pass"' in html, (
        "First screen must include a separate FAIL→PASS direction column "
        "(data-direction='fail-to-pass') per spec §8.4 direction split"
    )


def test_pass_to_fail_column_carries_count_and_base() -> None:
    """Given a replay report with pass_to_fail_count=4, pass_to_fail_base=6,
    When render_replay_report is called,
    Then the PASS→FAIL column exposes count (data-ptf-count='4') and
    base (data-ptf-base='6') per spec §8.4 'counts + bases'.

    TC-R17-3 | R17 §8.4 | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-ptf-count="4"' in html, (
        "PASS→FAIL column must carry data-ptf-count='4' "
        "(count of PASS→FAIL flips; spec §8.4 'counts + bases')"
    )
    assert 'data-ptf-base="6"' in html, (
        "PASS→FAIL column must carry data-ptf-base='6' "
        "(base = total old-PASS items; spec §8.4 'counts + bases')"
    )


def test_fail_to_pass_column_carries_count_and_base() -> None:
    """Given a replay report with fail_to_pass_count=3, fail_to_pass_base=4,
    When render_replay_report is called,
    Then the FAIL→PASS column exposes count (data-ftp-count='3') and
    base (data-ftp-base='4') per spec §8.4 'counts + bases'.

    TC-R17-3 | R17 §8.4 | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-ftp-count="3"' in html, (
        "FAIL→PASS column must carry data-ftp-count='3' "
        "(count of FAIL→PASS flips; spec §8.4 'counts + bases')"
    )
    assert 'data-ftp-base="4"' in html, (
        "FAIL→PASS column must carry data-ftp-base='4' "
        "(base = total old-FAIL items; spec §8.4 'counts + bases')"
    )


# ---------------------------------------------------------------------------
# Per-slice flip distribution (spec §8.4): a distribution block must follow
# the first screen, with an entry per slice.
# ---------------------------------------------------------------------------


def test_per_slice_flip_distribution_block_follows_first_screen() -> None:
    """Given a replay report with two slices,
    When render_replay_report is called,
    Then a per-slice flip distribution section
    (data-section='flip-distribution') follows the direction-split first
    screen (data-section='direction-split') in document order.

    TC-R17-3 | R17 §8.4 | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    first_screen_pos = html.find('data-section="direction-split"')
    distribution_pos = html.find('data-section="flip-distribution"')
    assert first_screen_pos != -1, (
        "First screen must be marked data-section='direction-split' "
        "per spec §8.4 direction-split first screen"
    )
    assert distribution_pos != -1, (
        "Per-slice distribution section must be marked "
        "data-section='flip-distribution' per spec §8.4"
    )
    assert first_screen_pos < distribution_pos, (
        f"Direction-split (pos={first_screen_pos}) must precede "
        f"flip-distribution (pos={distribution_pos}) per spec §8.4 layout"
    )


def test_per_slice_flip_distribution_names_each_slice() -> None:
    """Given a replay report with slices slice_a and slice_b,
    When render_replay_report is called,
    Then the flip-distribution block contains an entry for each slice.

    TC-R17-3 | R17 §8.4 per-slice flip distribution | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert "slice_a" in html, (
        "Per-slice flip distribution must name slice_a "
        "per spec §8.4 'per-slice flip distribution'"
    )
    assert "slice_b" in html, (
        "Per-slice flip distribution must name slice_b "
        "per spec §8.4 'per-slice flip distribution'"
    )


# ---------------------------------------------------------------------------
# Drill-down path: rate → case list → single-case old/new verdict + reasoning.
# The rendered page must carry a case-list section; each case row must show
# old and new verdict + reasoning side-by-side (data-col markers).
# ---------------------------------------------------------------------------


def test_drill_down_case_list_section_present() -> None:
    """Given a replay report with cases,
    When render_replay_report is called,
    Then the HTML contains a case-list drill-down section
    (data-section='case-list') per spec §8.4 'drill-down path'.

    TC-R17-3 | R17 §8.4 drill-down path rate → case list | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-section="case-list"' in html, (
        "Replay report must include a case-list section "
        "(data-section='case-list') per spec §8.4 drill-down path"
    )


def test_drill_down_case_exposes_old_and_new_verdict_side_by_side() -> None:
    """Given a replay report with cases carrying old/new verdicts,
    When render_replay_report is called,
    Then the case list exposes both old verdict (data-col='old-verdict')
    and new verdict (data-col='new-verdict') side-by-side.

    TC-R17-3 | R17 §8.4 'single-case old/new verdict+reasoning side-by-side' | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-col="old-verdict"' in html, (
        "Case drill-down must expose old verdict (data-col='old-verdict') "
        "side-by-side per spec §8.4"
    )
    assert 'data-col="new-verdict"' in html, (
        "Case drill-down must expose new verdict (data-col='new-verdict') "
        "side-by-side per spec §8.4"
    )


def test_drill_down_case_exposes_old_and_new_reasoning_side_by_side() -> None:
    """Given a replay report with cases carrying old/new reasoning,
    When render_replay_report is called,
    Then the case list exposes both old reasoning (data-col='old-reasoning')
    and new reasoning (data-col='new-reasoning') side-by-side.

    TC-R17-3 | R17 §8.4 'old/new verdict+reasoning side-by-side' | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    assert 'data-col="old-reasoning"' in html, (
        "Case drill-down must expose old reasoning (data-col='old-reasoning') "
        "per spec §8.4 'verdict+reasoning side-by-side'"
    )
    assert 'data-col="new-reasoning"' in html, (
        "Case drill-down must expose new reasoning (data-col='new-reasoning') "
        "per spec §8.4 'verdict+reasoning side-by-side'"
    )


# ---------------------------------------------------------------------------
# Route: GET /replay/{version_id}/case/{case_id} — fragment returning
# old + new verdict + reasoning side-by-side (R17 §8.4, R22 read-only).
# ---------------------------------------------------------------------------


def test_case_fragment_route_returns_verdict_and_reasoning() -> None:
    """Given a case id under a replay version,
    When GET /replay/{version_id}/case/{case_id} is called,
    Then the response is HTTP 200 with old-verdict + new-verdict +
    old-reasoning + new-reasoning side-by-side in the HTML fragment.

    TC-R17-3 | R17 §8.4 drill-down → single-case | R22 read-only | M5-T04r.
    In RED state this returns 404 (route not yet registered in replay.py).
    """
    client = TestClient(_make_replay_app(), raise_server_exceptions=True)
    response = client.get(
        f"/replay/{_FIXTURE_VERSION_ID}/case/case-001"
    )
    assert response.status_code == 200, (
        f"GET /replay/{{version_id}}/case/{{case_id}} must return 200; "
        f"got {response.status_code} (route absent in RED state)"
    )
    html = response.text
    assert 'data-col="old-verdict"' in html, (
        "Case fragment must expose old-verdict per spec §8.4 side-by-side"
    )
    assert 'data-col="new-verdict"' in html, (
        "Case fragment must expose new-verdict per spec §8.4 side-by-side"
    )
    assert 'data-col="old-reasoning"' in html, (
        "Case fragment must expose old-reasoning per spec §8.4"
    )
    assert 'data-col="new-reasoning"' in html, (
        "Case fragment must expose new-reasoning per spec §8.4"
    )


# ---------------------------------------------------------------------------
# Read-only contract (R22): replay report page must not expose write,
# abort, or override controls.
# ---------------------------------------------------------------------------


def test_page_is_read_only_no_write_controls() -> None:
    """Given a replay report page,
    When render_replay_report is called,
    Then the rendered HTML contains no abort, override, or approve controls.

    R22 | spec §8.1 §8.4 'report pages are read-only' | M5-T04r.
    """
    html = render_replay_report(_FIXTURE_REPORT)
    for pattern in (r"\babort\b", r"\boverride\b", r"\bapprove\b"):
        match = re.search(pattern, html, re.IGNORECASE)
        assert match is None, (
            f"Replay report page must NOT contain write controls "
            f"(found pattern {pattern!r}); page is read-only per R22"
        )
