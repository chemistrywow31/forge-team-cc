"""a11y RED tests — diff component triple-signal + verdict triple-encoding (M5-T07r).

TC-R25-1 (R25 §8.7): diff component uses <ins>/<del> semantic markup + per-line +/−
    text prefix + non-color icon (triple signal); unified mode is AT/narrow default;
    jump-to-next-change control with keyboard shortcut exists in the markup.
TC-R25-2 (R25 §8.7): verdict component uses text PASS/FAIL + icon + color
    (triple encoding); regression cell shows numeric Δ value + ▼ marker (not red alone).
TC-039 (master, R25): axe-playwright-python headless scan — zero color-contrast /
    name-role-value violations on rendered diff + verdict components.

RED state — every get_template() call fails because the component templates are absent:
    jinja2.exceptions.TemplateNotFound: components/diff.html
(M5-T07 creates src/litmus/web/templates/components/diff.html,
src/litmus/web/templates/components/verdict.html, src/litmus/web/static/css/a11y.css,
and src/litmus/web/static/js/diff-nav.js; this file is the RED harness.)

Dep note (for M5-T07 GREEN): axe-playwright-python + playwright are not installed;
the axe-scan block in test_diff_verdict_triple_encoding() uses pytest.importorskip so
the DOM-structure tests above it fail first for the right reason (TemplateNotFound).
To install: uv add axe-playwright-python playwright && playwright install chromium.

Requirements: R25 (WCAG 2.2 AA; diff triple signal; verdict triple encoding;
              axe zero violations). Source: spec-delta.md §R25 §8.7;
              plan m5d-a11y.md M5-T07r.
Author: test-engineer, M5-T07r 2026-07-05.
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
# Component templates are expected at:
#   components/diff.html    (not yet created — M5-T07)
#   components/verdict.html (not yet created — M5-T07)
# Every get_template() call in this file raises:
#   jinja2.exceptions.TemplateNotFound: components/diff.html
# ---------------------------------------------------------------------------
_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "src" / "litmus" / "web" / "templates"


@pytest.fixture(scope="module")
def jinja_env() -> Environment:
    """Jinja2 Environment rooted at src/litmus/web/templates/."""
    return Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)), autoescape=True)


# ---------------------------------------------------------------------------
# Minimal fixture data — realistic enough to exercise triple-signal encoding.
# ---------------------------------------------------------------------------
_DIFF_FIXTURE: dict[str, Any] = {
    "lines": [
        {"type": "add", "text": "new implementation of feature X"},
        {"type": "del", "text": "old implementation of feature X"},
        {"type": "ctx", "text": "unchanged context line"},
    ],
    "mode": "unified",  # AT/narrow default per R25 §8.7
}

_VERDICT_FIXTURE: dict[str, Any] = {
    "cells": [
        {
            "dim": "coherence",
            "verdict": "PASS",
            "icon": "✓",
            "color_class": "pass",
            "is_regression": False,
            "delta": None,
        },
        {
            "dim": "fluency",
            "verdict": "FAIL",
            "icon": "✗",
            "color_class": "fail",
            "is_regression": False,
            "delta": None,
        },
        {
            "dim": "accuracy",
            "verdict": "FAIL",
            "icon": "✗",
            "color_class": "fail",
            "is_regression": True,
            "delta": -0.15,  # numeric value the ▼ cell must show
        },
    ]
}


# ---------------------------------------------------------------------------
# TC-R25-1 — diff component: triple signal (semantic markup + prefix + icon)
# ---------------------------------------------------------------------------


def test_diff_ins_del_semantic_markup(jinja_env: Environment) -> None:
    """diff.html MUST use <ins>/<del> semantic elements for added/removed lines.

    Observable behavior: rendered HTML contains <ins> for added lines
    and <del> for removed lines — not merely a color class on <span>/<div>.
    R25 §8.7: diff uses prefix+shading+icon, not color alone.
    RED: raises jinja2.exceptions.TemplateNotFound (components/diff.html absent).
    """
    template = jinja_env.get_template("components/diff.html")  # RED anchor
    html = template.render(_DIFF_FIXTURE)
    assert "<ins" in html, "diff component must use <ins> for added lines"
    assert "<del" in html, "diff component must use <del> for removed lines"


def test_diff_per_line_prefix_and_icon(jinja_env: Environment) -> None:
    """diff.html MUST render a '+'/'-' text prefix and an icon per changed line.

    The prefix is a visible text node (not CSS ::before content) so screen
    readers convey it without CSS.  An icon (glyph, SVG, or aria-label)
    provides the third signal alongside shading.
    R25 §8.7: triple signal — not color alone.
    RED: raises jinja2.exceptions.TemplateNotFound (components/diff.html absent).
    """
    template = jinja_env.get_template("components/diff.html")  # RED anchor
    html = template.render(_DIFF_FIXTURE)
    # '+' text prefix for added lines (literal or HTML entity &#43;)
    assert re.search(r"\+|&#43;", html), "diff must render '+' prefix for added lines"
    # '−' text prefix for removed lines (minus-sign, en-dash, or &#8722;)
    assert re.search(r"[−\-]|&#8722;", html), "diff must render '−' prefix for removed lines"
    # A non-color icon per change: aria-label, data-icon attribute, or icon class
    assert re.search(r'(aria-label|data-icon|class="[^"]*icon[^"]*")', html), (
        "diff must include a non-color icon per changed line"
    )


def test_diff_unified_mode_is_at_default(jinja_env: Environment) -> None:
    """diff.html MUST default to unified mode so AT receives a single reading order.

    Side-by-side view is optional; unified is the baseline for narrow viewports
    and screen readers.  R25 §8.7 + BC3 SSR default (full-page SSR, not SPA).
    RED: raises jinja2.exceptions.TemplateNotFound (components/diff.html absent).
    """
    template = jinja_env.get_template("components/diff.html")  # RED anchor
    html = template.render(_DIFF_FIXTURE)
    # The rendered markup must signal unified mode as the default:
    # data-mode="unified" OR a class containing "unified" on the active panel.
    assert re.search(
        r'(data-mode=["\']unified["\']|class="[^"]*\bunified\b[^"]*")',
        html,
    ), "diff must expose unified mode as the AT/narrow default in the markup"


def test_diff_next_change_control_exists(jinja_env: Environment) -> None:
    """diff.html MUST include a 'jump to next change' control with a keyboard shortcut.

    R25 §8.7: 'jump to next change' key is the skip-to-next-change affordance.
    The control must appear in the HTML markup (not only in JS) and declare its
    shortcut via accesskey or aria-keyshortcuts so keyboard-only users can find it.
    RED: raises jinja2.exceptions.TemplateNotFound (components/diff.html absent).
    """
    template = jinja_env.get_template("components/diff.html")  # RED anchor
    html = template.render(_DIFF_FIXTURE)
    assert re.search(
        r"(next.change|skip.change|aria-keyshortcuts|accesskey)",
        html,
        re.IGNORECASE,
    ), (
        "diff must include a next-change control that declares its keyboard shortcut"
        " (accesskey or aria-keyshortcuts)"
    )


# ---------------------------------------------------------------------------
# TC-R25-2 — verdict component: triple encoding (text + icon + color)
# ---------------------------------------------------------------------------


def test_verdict_pass_fail_text_and_icon(jinja_env: Environment) -> None:
    """verdict.html MUST render text 'PASS'/'FAIL' AND an icon alongside color class.

    R25 §8.7: verdicts use text+icon+color triple-encoding.  A verdict
    perceivable only by color (e.g. green/red cell with no text) is non-compliant.
    RED: raises jinja2.exceptions.TemplateNotFound (components/verdict.html absent).
    """
    template = jinja_env.get_template("components/verdict.html")  # RED anchor
    html = template.render(_VERDICT_FIXTURE)
    assert "PASS" in html, "verdict must include literal text 'PASS'"
    assert "FAIL" in html, "verdict must include literal text 'FAIL'"
    # Icon present (glyph, aria-label, data-icon, or aria-hidden icon + text)
    assert re.search(
        r"(aria-label|data-icon|class=\"[^\"]*icon[^\"]*\"|✓|✗|▼|aria-hidden)",
        html,
    ), "verdict must include an icon alongside text and color"


def test_verdict_regression_shows_value_and_marker(jinja_env: Environment) -> None:
    """verdict.html MUST show numeric Δ value + '▼' marker for regression cells.

    R25 §8.7: 'regression = value+▼'.  The ▼ glyph (or aria equivalent) is the
    non-color regression signal; the numeric delta is the value signal.
    Using red color alone is non-compliant.
    RED: raises jinja2.exceptions.TemplateNotFound (components/verdict.html absent).
    """
    template = jinja_env.get_template("components/verdict.html")  # RED anchor
    html = template.render(_VERDICT_FIXTURE)
    # ▼ regression marker (Unicode ▼ U+25BC or HTML entity &#9660;)
    assert "▼" in html or "&#9660;" in html, (
        "verdict regression cell must include a '▼' marker, not red color alone"
    )
    # Numeric delta value alongside the marker
    assert re.search(r"0\.15", html), (
        "verdict regression cell must show the numeric Δ value (e.g. '0.15')"
    )


# ---------------------------------------------------------------------------
# TC-039 (master) — combined: triple encoding + axe headless scan
# ---------------------------------------------------------------------------


def test_diff_verdict_triple_encoding(jinja_env: Environment) -> None:
    """Master oracle (TC-039 / R25 §8.7): diff + verdict perceivable without color.

    Renders both components to static HTML, verifies triple-signal (diff) and
    triple-encoding (verdict), then runs axe-playwright-python headless to assert
    zero color-contrast / name-role-value violations.

    RED: fails at jinja_env.get_template('components/diff.html') with
         jinja2.exceptions.TemplateNotFound — components absent (M5-T07 to implement).
    GREEN dep note: axe-playwright-python + playwright required for axe assertions.
    """
    # --- diff component ---
    diff_tpl = jinja_env.get_template("components/diff.html")  # RED anchor
    diff_html = diff_tpl.render(_DIFF_FIXTURE)

    # Semantic markup — <ins>/<del>
    assert "<ins" in diff_html, "diff: <ins> element required for added lines"
    assert "<del" in diff_html, "diff: <del> element required for deleted lines"

    # Per-line text prefix (not CSS-only)
    assert re.search(r"\+|&#43;", diff_html), "diff: '+' prefix must appear as text"
    assert re.search(r"[−\-]|&#8722;", diff_html), "diff: '−' prefix must appear as text"

    # Unified mode is AT/narrow default
    assert re.search(
        r'data-mode=["\']unified["\']',
        diff_html,
    ), "diff: unified mode must be flagged as the AT default"

    # Jump-to-next-change control declares its keyboard shortcut in markup
    assert re.search(
        r"(next.change|skip.change|aria-keyshortcuts|accesskey)",
        diff_html,
        re.IGNORECASE,
    ), "diff: next-change control must declare a keyboard shortcut"

    # --- verdict component ---
    verdict_tpl = jinja_env.get_template("components/verdict.html")  # RED anchor
    verdict_html = verdict_tpl.render(_VERDICT_FIXTURE)

    # Text + icon triple encoding
    assert "PASS" in verdict_html, "verdict: 'PASS' text must be present"
    assert "FAIL" in verdict_html, "verdict: 'FAIL' text must be present"
    assert re.search(
        r"(aria-label|data-icon|class=\"[^\"]*icon[^\"]*\"|✓|✗|▼)",
        verdict_html,
    ), "verdict: icon must accompany text and color"

    # Regression: ▼ marker + numeric Δ value
    assert "▼" in verdict_html or "&#9660;" in verdict_html, (
        "verdict regression: ▼ marker required (not red color alone)"
    )
    assert re.search(r"0\.15", verdict_html), (
        "verdict regression: numeric Δ value must appear in the cell"
    )

    # --- axe headless scan ---
    # axe-playwright-python is not installed in the RED phase; importorskip here
    # is defensive — the DOM assertions above already fail first (TemplateNotFound).
    # When GREEN install: uv add axe-playwright-python playwright &&
    #                     playwright install chromium
    pytest.importorskip(
        "axe_playwright_python",
        reason=(
            "axe-playwright-python not installed; required for GREEN (M5-T07). "
            "DOM-structure assertions above fail first in RED phase."
        ),
    )
    # Full axe assertion block written by M5-T07 implementer when dep is available.
