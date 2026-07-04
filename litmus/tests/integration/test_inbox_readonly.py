"""Integration tests — approval inbox SSR skeleton (M4-T11r, RED).

TC-M4-22a (R22, §8.3): inbox list page has no approve control (structural); report page
    has no approve/abort control (read-only).
TC-M4-22b (R22):       abort is CLI-only; no report endpoint exposes mid-run abort.
TC-M4-22c (R22, §8.3): inbox has three tab anchors — pending / decided / audit.
TC-M4-22d (R22, §8.3): approve / return controls exist ONLY on the evidence-rendered
    detail page, never on the inbox list.
TC-M4-22e (R22, §8.3): inbox detail sidebar regression summary contains no aggregate
    score element (aggregate is navigation-only; R23 applies here too).
TC-M4-22f (R22, BC3):  sign-off actions (approve / return form) use method="post"
    (full-page POST-Redirect-GET pattern; approval-class action per BC3).

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.routers.inbox'
(M4-T11 creates src/litmus/api/routers/inbox.py and
src/litmus/web/templates/inbox.html; this file is the RED harness.)

Requirements: R22 (report pages read-only; only write surfaces are inbox + label form;
              mid-run abort CLI-only), R23 (aggregate navigation-only — applies to sidebar),
              BC3 (approval-class actions full-page PRG).
Source: spec-delta.md §R22 §R23; plan m4f-inbox-notify.md M4-T11r.
Author: test-engineer, M4-T11r 2026-07-04.
Milestone: M4f.
"""

from __future__ import annotations

import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T11 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.routers.inbox'
# ---------------------------------------------------------------------------
from litmus.api.routers.inbox import router as inbox_router  # noqa: F401  # RED anchor

# ---------------------------------------------------------------------------
# Minimal test app: only the inbox router is mounted so assertions are
# isolated from unrelated routes.  M4-T11 populates inbox_router with:
#   GET /inbox          → list page (pending/decided/audit tabs)
#   GET /inbox/{id}     → evidence-rendered detail page (approve/return here)
# ---------------------------------------------------------------------------


def _make_app() -> FastAPI:
    app = FastAPI()
    app.include_router(inbox_router)
    return app


# ---------------------------------------------------------------------------
# TC-M4-22a — inbox list has no approve control; report page is read-only
#
# Behavioral: the list page HTML must structurally lack an approve button or
# form action.  "Structural" means the element must be absent from the
# rendered DOM, not merely hidden or disabled.
# ---------------------------------------------------------------------------


def test_inbox_list_has_no_approve_control() -> None:
    """Given the inbox list page (GET /inbox),
    When the HTML is rendered,
    Then no approve button, approve form action, or approve link is present.

    TC-M4-22a | R22 | spec-delta §R22 'only write surfaces are inbox + label form';
    §8.3 'list page has NO approve control (structural)' | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)
    response = client.get("/inbox", follow_redirects=False)
    assert response.status_code == 200, (
        f"GET /inbox must return 200; got {response.status_code}"
    )
    html = response.text

    # Structural absence: none of these patterns may appear on the list page.
    for pattern in (
        r'(?i)<button[^>]*>\s*approve\s*</button>',
        r'(?i)action\s*=\s*["\'][^"\']*approve[^"\']*["\']',
        r'(?i)<a[^>]*href\s*=\s*["\'][^"\']*approve[^"\']*["\']',
    ):
        match = re.search(pattern, html)
        assert match is None, (
            f"Inbox list page MUST NOT contain approve control; "
            f"found pattern {pattern!r} in rendered HTML "
            "(R22 §8.3 structural: approve only on detail page)"
        )


def test_report_page_has_no_approve_or_abort_control() -> None:
    """Given a report page (any status including 'running'),
    When the page is rendered,
    Then no approve or abort control is present (read-only; R22).

    TC-M4-22a | R22 | spec-delta §R22 'report pages MUST be read-only' | M4-T11r.
    Note: TC-032 covers abort absence on report pages; this TC asserts approve
    absence, completing the read-only constraint.
    """
    # Use the existing report render service (litmus.api.services.report_render).
    # If that module does not exist yet this test also fails RED — correct.
    from litmus.api.services.report_render import render_run_report

    running_result = {
        "run_id": "run-m4t11r-test",
        "status": "running",
        "cost_so_far": "0.012",
        "non_negotiable_verdicts": [],
        "anomalies": [],
        "matrix": [],
        "paired_delta": None,
    }
    html = render_run_report(running_result)

    for pattern in (r'(?i)\bapprove\b', r'(?i)\babort\b', r'(?i)\bcancel.run\b'):
        match = re.search(pattern, html)
        assert match is None, (
            f"Report page must NOT contain '{pattern}' control; "
            "report pages are strictly read-only per R22"
        )


# ---------------------------------------------------------------------------
# TC-M4-22b — abort is CLI-only; no report or inbox endpoint exposes abort
# ---------------------------------------------------------------------------


def test_no_abort_control_on_inbox_list_or_detail() -> None:
    """Given the inbox list and a representative detail page,
    When rendered,
    Then neither page contains an abort control (abort is CLI-only per R22).

    TC-M4-22b | R22 | spec-delta §R22 'mid-run abort MUST be a CLI action,
    absent from report pages' | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)

    # List page: no abort.
    list_response = client.get("/inbox", follow_redirects=False)
    assert list_response.status_code == 200
    for pattern in (r'(?i)\babort\b', r'(?i)\bcancel.run\b', r'(?i)\bstop.run\b'):
        assert re.search(pattern, list_response.text) is None, (
            f"Inbox list page MUST NOT contain abort control "
            f"(pattern {pattern!r}); abort is CLI-only per R22"
        )

    # Detail page: no abort either.
    detail_response = client.get("/inbox/fixture-item-01", follow_redirects=False)
    assert detail_response.status_code in (200, 302), (
        f"GET /inbox/fixture-item-01 must return 200 or redirect; "
        f"got {detail_response.status_code}"
    )
    detail_html = (
        detail_response.text
        if detail_response.status_code == 200
        else ""
    )
    for pattern in (r'(?i)\babort\b', r'(?i)\bcancel.run\b', r'(?i)\bstop.run\b'):
        assert re.search(pattern, detail_html) is None, (
            f"Inbox detail page MUST NOT contain abort control "
            f"(pattern {pattern!r}); abort is CLI-only per R22"
        )


def test_no_abort_endpoint_registered() -> None:
    """Given the inbox router's full route table,
    When enumerated,
    Then no route path contains 'abort' (abort is CLI-only; R22).

    TC-M4-22b | R22 | spec-delta §R22 | M4-T11r.
    """
    app = _make_app()
    abort_routes = [
        route.path  # type: ignore[union-attr]
        for route in app.routes
        if hasattr(route, "path") and "abort" in route.path.lower()
    ]
    assert not abort_routes, (
        f"Inbox router must register NO abort route; found: {abort_routes}. "
        "Abort is exclusively 'litmus run abort <id>' CLI per R22."
    )


# ---------------------------------------------------------------------------
# TC-M4-22c — inbox has three tabs: pending / decided / audit
# ---------------------------------------------------------------------------


def test_inbox_list_has_pending_decided_audit_tabs() -> None:
    """Given the inbox list page (GET /inbox),
    When the HTML is rendered,
    Then tab anchors (or nav elements) for 'pending', 'decided', and 'audit'
    are all present.

    TC-M4-22c | R22, §8.3 | 'three tabs (pending/decided/audit)' | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)
    response = client.get("/inbox", follow_redirects=False)
    assert response.status_code == 200
    html = response.text

    for tab in ("pending", "decided", "audit"):
        assert re.search(rf'(?i)\b{tab}\b', html), (
            f"Inbox list page must include a '{tab}' tab "
            f"(R22 §8.3 three-tab inbox: pending/decided/audit)"
        )


# ---------------------------------------------------------------------------
# TC-M4-22d — approve / return controls exist ONLY on detail page
# ---------------------------------------------------------------------------


def test_detail_page_has_approve_and_return_controls() -> None:
    """Given the inbox detail page (GET /inbox/{id}),
    When the evidence-rendered HTML is inspected,
    Then approve and return controls are present.

    TC-M4-22d | R22, §8.3 | 'approve exists only on evidence-rendered detail page'
    | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)
    response = client.get("/inbox/fixture-item-01", follow_redirects=False)
    assert response.status_code == 200, (
        f"GET /inbox/fixture-item-01 must return 200; got {response.status_code}"
    )
    html = response.text

    assert re.search(r'(?i)\bapprove\b', html), (
        "Inbox detail page must expose an approve control (R22 §8.3: approve "
        "exists only on evidence-rendered detail page)"
    )
    assert re.search(r'(?i)\breturn\b', html), (
        "Inbox detail page must expose a return control (R22 §8.3: "
        "approve/return controls on the evidence-rendered detail)"
    )


def test_approve_control_absent_from_list_present_on_detail() -> None:
    """Given the inbox list and detail pages side by side,
    When list HTML is inspected, Then no approve button is present.
    When detail HTML is inspected, Then an approve control is present.

    TC-M4-22d | R22, §8.3 | structural separation list vs. detail | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)

    list_html = client.get("/inbox", follow_redirects=False).text
    detail_html = client.get(
        "/inbox/fixture-item-01", follow_redirects=False
    ).text

    # List: structurally absent.
    assert re.search(
        r'(?i)<button[^>]*>\s*approve\s*</button>', list_html
    ) is None, "Inbox list MUST NOT contain an approve button (structural; R22 §8.3)"

    # Detail: must be present.
    assert re.search(r'(?i)\bapprove\b', detail_html), (
        "Inbox detail MUST contain an approve control (R22 §8.3)"
    )


# ---------------------------------------------------------------------------
# TC-M4-22e — inbox sidebar regression summary has no aggregate score
# ---------------------------------------------------------------------------


def test_inbox_detail_sidebar_has_no_aggregate_score() -> None:
    """Given the inbox detail page with a regression-summary sidebar,
    When rendered,
    Then the sidebar contains no aggregate score element
    (aggregate is navigation-only per R23; the approval decision is per-slice,
    not on the aggregate).

    TC-M4-22e | R22, R23, §8.3 | 'sidebar regression summary contains NO
    aggregate score' | M4-T11r.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)
    response = client.get("/inbox/fixture-item-01", follow_redirects=False)
    assert response.status_code == 200
    html = response.text

    # The sidebar section must exist.
    assert re.search(r'data-section=["\']regression-summary["\']', html), (
        "Inbox detail must include a data-section='regression-summary' sidebar "
        "(R22 §8.3 evidence-rendered detail with regression context)"
    )

    # Within the sidebar, no aggregate score row should appear.
    sidebar_match = re.search(
        r'data-section=["\']regression-summary["\'](.{0,2000})',
        html,
        re.DOTALL,
    )
    sidebar_block = sidebar_match.group(1) if sidebar_match else html
    assert re.search(r'(?i)data-row=["\']aggregate["\']', sidebar_block) is None, (
        "Regression-summary sidebar MUST NOT contain data-row='aggregate'; "
        "aggregate is navigation-only (R23) and MUST NOT appear in the "
        "approval decision surface (R22 §8.3)"
    )


# ---------------------------------------------------------------------------
# TC-M4-22f — sign-off actions use full-page PRG (method="post", no JS-only)
# ---------------------------------------------------------------------------


def test_sign_off_forms_use_post_method() -> None:
    """Given the inbox detail page with approve / return controls,
    When the form markup is inspected,
    Then the approve and return actions are <form method="post"> elements
    (full-page POST-Redirect-Get; approval-class action per BC3).

    TC-M4-22f | R22, BC3 | 'approval-class actions are full-page PRG' | M4-T11r.
    BC3: 'approval-class actions full-page PRG; async progress by polling'.
    """
    client = TestClient(_make_app(), raise_server_exceptions=True)
    response = client.get("/inbox/fixture-item-01", follow_redirects=False)
    assert response.status_code == 200
    html = response.text

    # At least one <form method="post"> must be present for the sign-off action.
    assert re.search(r'(?i)<form[^>]+method\s*=\s*["\']post["\']', html), (
        "Inbox detail must contain at least one <form method='post'> for "
        "the approve / return sign-off action (BC3 full-page PRG; "
        "approval-class actions must not be JS-only)"
    )
