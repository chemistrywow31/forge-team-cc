"""a11y RED tests — aria-live region, full-page PRG, focus-landing, no scroll-gating.

TC-R25-3 (R25 §8.7): status region MUST have aria-live="polite" and support
    run-complete / approval-arrived / guard-met event announcements.
TC-R25-4 (R25 §8.7): approval-class actions are full-page PRG (method="post",
    no hx-swap on the form); each htmx swap declares a focus-landing target;
    no submit/enable condition is gated on scroll position or dwell time.
TC-038 (master, R25): combined DOM assertions covering all M5-T08 scenarios.

RED state — get_template() raises TemplateNotFound because the component
templates are absent:
    jinja2.exceptions.TemplateNotFound: components/live_region.html
    jinja2.exceptions.TemplateNotFound: components/prg_form.html
(M5-T08 creates src/litmus/web/templates/components/live_region.html,
 src/litmus/web/templates/components/prg_form.html, and
 src/litmus/web/static/js/focus-landing.js; this file is the RED harness.)

Requirements: R25 (WCAG 2.2 AA; aria-live=polite; full-page PRG;
              focus-landing; no scroll/dwell gating). Source: spec-delta.md
              §R25 §8.7 BC3; plan m5d-a11y.md M5-T08r.
Author: test-engineer, M5-T08r 2026-07-05.
Milestone: M5.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from jinja2 import Environment, FileSystemLoader

# ---------------------------------------------------------------------------
# Jinja2 template environment — root is src/litmus/web/templates/.
# Component templates expected at:
#   components/live_region.html  (absent — M5-T08 creates it)
#   components/prg_form.html     (absent — M5-T08 creates it)
# Every get_template() call raises:
#   jinja2.exceptions.TemplateNotFound: components/live_region.html
# ---------------------------------------------------------------------------
_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "src" / "litmus" / "web" / "templates"


@pytest.fixture(scope="module")
def jinja_env() -> Environment:
    """Jinja2 Environment rooted at src/litmus/web/templates/."""
    return Environment(
        loader=FileSystemLoader(str(_TEMPLATES_DIR)),
        autoescape=True,
    )


# ---------------------------------------------------------------------------
# Minimal fixture data — realistic enough to exercise every assertion.
# ---------------------------------------------------------------------------
_LIVE_REGION_FIXTURE: dict[str, Any] = {
    "events": [
        {"kind": "run_complete", "message": "Run R-42 finished"},
        {"kind": "approval_arrived", "message": "ChangeSet CS-17 awaiting approval"},
        {"kind": "guard_met", "message": "All guards met for SV-3"},
    ]
}

_PRG_FORM_FIXTURE: dict[str, Any] = {
    "action": "/inbox/17/approve",
    "submit_label": "Approve",
    "version_token": "vt-abc123",
    "csrf_token": "csrf-test-token",
}


# ---------------------------------------------------------------------------
# TC-R25-3 — live region: aria-live=polite + event announcement support
# ---------------------------------------------------------------------------


def test_live_region_aria_live_polite(jinja_env: Environment) -> None:
    """live_region.html MUST include an aria-live="polite" status region.

    R25 §8.7: async completion announces via aria-live=polite so screen readers
    receive status updates without focus movement.
    RED: raises jinja2.exceptions.TemplateNotFound (live_region.html absent).
    """
    template = jinja_env.get_template("components/live_region.html")  # RED anchor
    html = template.render(_LIVE_REGION_FIXTURE)
    assert 'aria-live="polite"' in html, (
        "live_region must include an aria-live='polite' status region"
    )


def test_live_region_announces_run_complete_approval_guard(
    jinja_env: Environment,
) -> None:
    """live_region.html MUST render messages for all three governance events.

    R25 §8.7 通告事件表: run-complete, approval-arrived, and guard-met events
    must produce visible text in the aria-live region so AT announces them.
    RED: raises jinja2.exceptions.TemplateNotFound (live_region.html absent).
    """
    template = jinja_env.get_template("components/live_region.html")  # RED anchor
    html = template.render(_LIVE_REGION_FIXTURE)
    assert "Run R-42 finished" in html, "live_region must render run_complete event message"
    assert "ChangeSet CS-17 awaiting approval" in html, (
        "live_region must render approval_arrived event message"
    )
    assert "All guards met for SV-3" in html, "live_region must render guard_met event message"


# ---------------------------------------------------------------------------
# TC-R25-4 — htmx swap focus target, full-page PRG, no scroll/dwell gating
# ---------------------------------------------------------------------------


def test_htmx_swap_declares_focus_landing_target(jinja_env: Environment) -> None:
    """live_region.html MUST declare a focus-landing target for each htmx swap.

    R25 §8.7: every htmx swap must define a focus target so keyboard users
    land predictably after async polling updates.  The data-focus-target
    attribute (read by focus-landing.js) or an hx-on::after-settle hook
    must appear in the markup — progressive enhancement.
    RED: raises jinja2.exceptions.TemplateNotFound (live_region.html absent).
    """
    template = jinja_env.get_template("components/live_region.html")  # RED anchor
    html = template.render(_LIVE_REGION_FIXTURE)
    assert re.search(
        r"(data-focus-target|data-focus-after-swap|after-settle)",
        html,
    ), (
        "live_region: each htmx swap must declare a focus-landing target "
        "(data-focus-target or hx-on::after-settle)"
    )


def test_approval_form_is_full_page_prg(jinja_env: Environment) -> None:
    """prg_form.html MUST render method='post' with no htmx swap attributes.

    R25 §8.7 + BC3: approval-class actions are full-page PRG
    (POST→redirect→GET), not in-place htmx swaps.  The <form> element must
    carry method='post' and MUST NOT carry hx-post/hx-swap (which would
    intercept the submit and bypass PRG, also breaking anti-double-submit).
    RED: raises jinja2.exceptions.TemplateNotFound (prg_form.html absent).
    """
    template = jinja_env.get_template("components/prg_form.html")  # RED anchor
    html = template.render(_PRG_FORM_FIXTURE)
    # Full-page POST is required.
    assert re.search(r"<form[^>]+method=[\"']post[\"']", html, re.IGNORECASE), (
        "approval form must use method='post' (full-page PRG, not htmx swap)"
    )
    # No htmx interception on the form — would bypass PRG if present.
    form_match = re.search(r"<form[^>]+>", html, re.IGNORECASE)
    if form_match:
        form_tag = form_match.group(0)
        assert "hx-post" not in form_tag, (
            "approval form must not carry hx-post (would bypass full-page PRG)"
        )
        assert "hx-swap" not in form_tag, (
            "approval form must not carry hx-swap (would bypass full-page PRG)"
        )


def test_no_scroll_dwell_gating(jinja_env: Environment) -> None:
    """prg_form.html MUST NOT gate submit enablement on scroll or dwell time.

    R25 §8.7: no enable condition may depend on scroll position or dwell time.
    A submit button that becomes active only after scrolling to the bottom or
    waiting N seconds is inaccessible to keyboard and AT users.
    RED: raises jinja2.exceptions.TemplateNotFound (prg_form.html absent).
    """
    template = jinja_env.get_template("components/prg_form.html")  # RED anchor
    html = template.render(_PRG_FORM_FIXTURE)
    scroll_dwell = re.compile(
        r"(scrollY|scrollTop|scroll_position|onscroll|dwell|setTimeout)",
        re.IGNORECASE,
    )
    assert not scroll_dwell.search(html), (
        "approval form must not gate submit enablement on scroll position or dwell time"
    )


# ---------------------------------------------------------------------------
# TC-038 (master) — combined: aria-live + PRG + focus-landing + no scroll-gating
# ---------------------------------------------------------------------------


def test_aria_live_prg_focus_no_scroll_gating(jinja_env: Environment) -> None:
    """Master oracle (TC-038 / R25 §8.7): all dynamic-interaction a11y properties.

    Renders live_region.html and prg_form.html and verifies:
    1. aria-live='polite' region for run-complete/approval-arrived/guard-met.
    2. Each htmx swap declares a focus-landing target.
    3. Approval form uses full-page PRG (method=post, no hx-swap on form).
    4. No submit/enable condition is gated on scroll position or dwell time.

    RED: fails at jinja_env.get_template('components/live_region.html') —
         templates absent (M5-T08 to create).
    """
    # --- live region ---
    live_tpl = jinja_env.get_template("components/live_region.html")  # RED anchor
    live_html = live_tpl.render(_LIVE_REGION_FIXTURE)

    # 1. aria-live=polite status region.
    assert 'aria-live="polite"' in live_html, (
        "live_region: aria-live='polite' required for async event announcements"
    )

    # Event messages must be renderable in the region.
    assert "Run R-42 finished" in live_html, "live_region: run_complete event message must appear"
    assert "ChangeSet CS-17 awaiting approval" in live_html, (
        "live_region: approval_arrived event message must appear"
    )
    assert "All guards met for SV-3" in live_html, (
        "live_region: guard_met event message must appear"
    )

    # 2. Focus-landing target declared per htmx swap.
    assert re.search(
        r"(data-focus-target|data-focus-after-swap|after-settle)",
        live_html,
    ), "live_region: htmx swap must declare a focus-landing target"

    # --- approval form ---
    prg_tpl = jinja_env.get_template("components/prg_form.html")
    prg_html = prg_tpl.render(_PRG_FORM_FIXTURE)

    # 3. Full-page PRG: method=post, no hx-swap on the form.
    assert re.search(r"<form[^>]+method=[\"']post[\"']", prg_html, re.IGNORECASE), (
        "approval form: method='post' required for full-page PRG"
    )
    form_match = re.search(r"<form[^>]+>", prg_html, re.IGNORECASE)
    if form_match:
        assert "hx-swap" not in form_match.group(0), (
            "approval form must not carry hx-swap (bypasses PRG)"
        )

    # 4. No scroll/dwell gating.
    assert not re.search(
        r"(scrollY|scrollTop|onscroll|dwell|setTimeout)",
        prg_html,
        re.IGNORECASE,
    ), "approval form must not gate enablement on scroll or dwell"
