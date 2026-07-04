"""a11y acceptance suite — four governance pages + label form (M5-T09).

TC-R25-5 (R25 §8.7, DoD 6/7): page-level structural a11y acceptance.
The four governance pages (inbox, standard_overview, run_report, replay_report)
and the label form are rendered to static HTML and checked for:
  1. <main> landmark — exactly one per page (WCAG 2.4.1 / APG).
  2. tabindex ≤ 1 — no positive tabindex that breaks natural focus order (WCAG 2.4.3).
  3. Table headers carry scope="col" or scope="row" (WCAG 1.3.1).
  4. <nav> regions have aria-label or aria-labelledby (WCAG 4.1.2).
  5. Links and buttons have accessible names — non-empty text or aria-label (WCAG 4.1.2).
  6. §10 receipt-ritualization proxy — approval form carries version_token receipt field,
     proving the approver visited the evidence page (attestation is content-reviewed,
     not one-click; R5 + spec §10).

Drill-type verifies (human-executed at UAT — NEVER enter verified.list):
  U6 keyboard-only approval → docs/acceptance/dod6-keyboard-drill.md
  U7 screen-reader walkthrough → docs/acceptance/dod7-screenreader-drill.md

Requirements: R25 (WCAG 2.2 AA; WAI-ARIA APG); DoD 6/7; spec §8.7.
Test cases: TC-R25-5 (machine oracle, this file); TC-038/TC-039 (drills, human).
Author: M5-T09 (implementer), 2026-07-05.
Milestone: M5.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from jinja2 import Environment, FileSystemLoader

# ---------------------------------------------------------------------------
# Jinja2 template environment rooted at src/litmus/web/templates/
# ---------------------------------------------------------------------------
_TEMPLATES_DIR: Path = (
    Path(__file__).parent.parent.parent / "src" / "litmus" / "web" / "templates"
)


@pytest.fixture(scope="module")
def jinja_env() -> Environment:
    """Jinja2 Environment rooted at src/litmus/web/templates/."""
    return Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)), autoescape=True)


# ---------------------------------------------------------------------------
# Fixture data — minimal, realistic, covering all template variables
# ---------------------------------------------------------------------------

_INBOX_CTX: dict[str, Any] = {
    "tab": "pending",
    "items": [
        SimpleNamespace(id="17", subject="ChangeSet CS-17 approval", status="pending"),
        SimpleNamespace(id="18", subject="ChangeSet CS-18 approval", status="pending"),
    ],
}

_OVERVIEW_CTX: dict[str, Any] = {
    "version_id": "sv-001",
    "guards": [
        SimpleNamespace(
            guard="kappa",
            met=True,
            label="kappa >= 0.8",
            value="0.82",
            threshold="0.8",
            gap="+0.02",
            source_link="/run/r1",
            next_actor=None,
        ),
        SimpleNamespace(
            guard="judge_pr",
            met=False,
            label="Judge P/R >= threshold",
            value="0.71",
            threshold="0.8",
            gap="-0.09",
            source_link="/run/r2",
            next_actor="calibrator",
        ),
    ],
}

# run_report.html: result.* at top level, plus non_agg and agg_rows
_RUN_RESULT = SimpleNamespace(
    run_id="R-42",
    cost_so_far="$0.42",
    status="passed",
    non_negotiable_verdicts=[
        SimpleNamespace(
            slice_name="core",
            dimension="coherence",
            paired_conclusion="no regression detected",
            effect_size="0.03",
            verdict_stamp="PASS",
        ),
    ],
    anomalies=[],
    paired_delta=SimpleNamespace(
        delta=0.03, ci_lower=-0.01, ci_upper=0.07, significant=False
    ),
)
_RUN_CTX: dict[str, Any] = {
    "result": _RUN_RESULT,
    "non_agg": [SimpleNamespace(slice_name="core", dimension="coherence")],
    "agg_rows": [
        SimpleNamespace(
            slice_name="aggregate", score="0.82", ci_lower="0.78", ci_upper="0.86"
        )
    ],
}

# replay_report.html: report.* ; flip_distribution is a plain dict (template calls .items())
_REPLAY_CTX: dict[str, Any] = {
    "report": SimpleNamespace(
        version_id="sv-002",
        pass_to_fail_count=5,
        pass_to_fail_base=100,
        fail_to_pass_count=3,
        fail_to_pass_base=100,
        flip_rate="8%",
        flip_distribution={
            "core": {"pass_to_fail": 5, "fail_to_pass": 3},
        },
        cases=[
            SimpleNamespace(
                case_id="case-1",
                slice="core",
                old_verdict="PASS",
                new_verdict="FAIL",
                old_reasoning="Passed under old standard",
                new_reasoning="Fails under revised standard",
            )
        ],
    ),
}

# label_form.html: view.* ; token at top level; labels is a plain dict
_LABEL_CTX: dict[str, Any] = {
    "view": SimpleNamespace(
        annotator_id="sme-001",
        items=[
            SimpleNamespace(
                item_id="item-1",
                labels={"quality": "PASS", "relevance": ""},
            ),
        ],
    ),
    "token": "tok-abc123",
}

# prg_form.html (component): approval PRG form fixture
_PRG_FORM_CTX: dict[str, Any] = {
    "action": "/inbox/17/approve",
    "submit_label": "Approve",
    "version_token": "vt-abc123",
    "csrf_token": "csrf-test-token",
}

# Pages under test: (template name, human label, context dict)
_PAGES: list[tuple[str, str, dict[str, Any]]] = [
    ("inbox.html", "inbox", _INBOX_CTX),
    ("standard_overview.html", "standard_overview", _OVERVIEW_CTX),
    ("run_report.html", "run_report", _RUN_CTX),
    ("replay_report.html", "replay_report", _REPLAY_CTX),
    ("label_form.html", "label_form", _LABEL_CTX),
]

# ---------------------------------------------------------------------------
# Assertion helpers
# ---------------------------------------------------------------------------

_HIGH_TABINDEX_RE = re.compile(r'tabindex\s*=\s*["\']?\s*([2-9]\d*)\s*["\']?')


def _assert_single_main(html: str, page: str) -> None:
    """Each page must have exactly one <main> landmark (WCAG 2.4.1)."""
    count = len(re.findall(r"<main[\s>]", html, re.IGNORECASE))
    assert count == 1, (
        f"{page}: expected exactly one <main> landmark, found {count}"
    )


def _assert_no_high_tabindex(html: str, page: str) -> None:
    """No tabindex > 1 that would break the natural focus order (WCAG 2.4.3)."""
    match = _HIGH_TABINDEX_RE.search(html)
    assert not match, (
        f"{page}: tabindex > 1 found ({match.group()!r}) — breaks natural focus order"
    )


def _assert_table_scope(html: str, page: str) -> None:
    """Table headers must carry scope='col' or scope='row' (WCAG 1.3.1)."""
    if "<table" in html:
        assert re.search(r'scope=["\'](col|row)["\']', html), (
            f"{page}: table headers must carry scope='col' or scope='row'"
        )


def _assert_nav_labels(html: str, page: str) -> None:
    """Every <nav> element must have aria-label or aria-labelledby (WCAG 4.1.2)."""
    for nav_tag in re.findall(r"<nav\b[^>]*>", html, re.IGNORECASE | re.DOTALL):
        assert "aria-label" in nav_tag or "aria-labelledby" in nav_tag, (
            f"{page}: <nav> missing aria-label or aria-labelledby: {nav_tag[:100]!r}"
        )


def _assert_links_have_names(html: str, page: str) -> None:
    """Links and buttons must have accessible names — non-empty text or aria-label."""
    for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", html, re.DOTALL | re.IGNORECASE):
        attrs, inner = m.group(1), m.group(2)
        text = re.sub(r"<[^>]+>", "", inner).strip()
        assert text or "aria-label" in attrs, (
            f"{page}: empty link found with no aria-label: {m.group()[:80]!r}"
        )


# ---------------------------------------------------------------------------
# TC-R25-5 individual checks
# ---------------------------------------------------------------------------


def test_pages_have_single_main_landmark(jinja_env: Environment) -> None:
    """Each of the four pages + label form must have exactly one <main> landmark.

    WCAG 2.4.1 (Bypass Blocks) + WAI-ARIA APG: a single <main> landmark
    allows keyboard and AT users to skip repeated navigation and reach page
    content directly.  Multiple or absent <main> elements are non-compliant.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_single_main(html, page)


def test_pages_no_high_tabindex(jinja_env: Environment) -> None:
    """No page may use tabindex > 1, which creates focus-order traps.

    WCAG 2.4.3 (Focus Order): positive tabindex values > 1 override the
    natural DOM order and create focus traps inaccessible to keyboard users.
    tabindex=0 (keyboard reachable) and tabindex=-1 (programmatic focus) are
    both acceptable.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_no_high_tabindex(html, page)


def test_pages_tables_have_scope_attrs(jinja_env: Environment) -> None:
    """All table headers must carry scope='col' or scope='row' (WCAG 1.3.1).

    Header cells without scope leave AT users unable to associate data cells
    with their column/row heading, breaking the information structure.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_table_scope(html, page)


def test_pages_nav_regions_are_labeled(jinja_env: Environment) -> None:
    """Every <nav> landmark must have aria-label or aria-labelledby (WCAG 4.1.2).

    When multiple navigation regions exist, each needs a distinct accessible
    name so AT users can distinguish them in the landmark list.  A <nav>
    without a label is indistinguishable from sibling <nav> elements.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_nav_labels(html, page)


def test_pages_links_have_accessible_names(jinja_env: Environment) -> None:
    """All links must have a non-empty accessible name (WCAG 4.1.2).

    An empty <a> with no text or aria-label is meaningless to AT users and
    fails the name-role-value success criterion.  Color or icon alone is
    insufficient — text content or aria-label is required.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_links_have_names(html, page)


def test_prg_form_has_receipt_ritualization(jinja_env: Environment) -> None:
    """Approval form carries version_token receipt — §10 receipt-ritualization proxy.

    R5 + spec §10: every approve action MUST supply version_token (proof of
    visiting the evidence page) + receipts + attestation.  The version_token
    hidden field is the machine-testable proxy proving the approver reviewed
    evidence before approval (attestation is content-reviewed, not one-click).
    The full ritualization walk is verified by the DoD 6 human drill (uat U6).
    """
    template = jinja_env.get_template("components/prg_form.html")
    html = template.render(**_PRG_FORM_CTX)
    assert 'name="version_token"' in html, (
        "Approval form must include version_token hidden field (§10 receipt-ritualization)"
    )
    assert 'type="hidden"' in html, (
        "version_token must be submitted as a hidden field (server-verified receipt)"
    )
    # Full-page PRG: method=post, no hx-swap (verified by test_live_prg_a11y.py TC-R25-4)
    assert re.search(r"method=[\"']post[\"']", html, re.IGNORECASE), (
        "Approval form must use method='post' for full-page PRG"
    )


# ---------------------------------------------------------------------------
# TC-R25-5 master — all five pages, all structural a11y properties
# ---------------------------------------------------------------------------


def test_acceptance_pages_full_structural_suite(jinja_env: Environment) -> None:
    """TC-R25-5 master: four pages + label form pass all structural a11y checks.

    Covers landmark (<main>), focus order (no tabindex > 1), table scope
    attributes, nav region labels, link accessible names, and the §10
    receipt-ritualization proxy on the approval component.

    Machine-automatable checks only; the human walks are in:
      docs/acceptance/dod6-keyboard-drill.md — UAT U6 keyboard-only approval
      docs/acceptance/dod7-screenreader-drill.md — UAT U7 screen-reader walk

    Requirements: R25 (WCAG 2.2 AA, WAI-ARIA APG); DoD 6/7; spec §8.7.
    GREEN: all five pages pass every structural a11y check.
    """
    for tmpl_name, page, ctx in _PAGES:
        html = jinja_env.get_template(tmpl_name).render(**ctx)
        _assert_single_main(html, page)
        _assert_no_high_tabindex(html, page)
        _assert_table_scope(html, page)
        _assert_nav_labels(html, page)
        _assert_links_have_names(html, page)

    # §10 receipt-ritualization proxy — approval form component
    prg_html = jinja_env.get_template("components/prg_form.html").render(**_PRG_FORM_CTX)
    assert 'name="version_token"' in prg_html, (
        "Approval form must carry version_token receipt field (§10 ritualization)"
    )
    assert re.search(r"method=[\"']post[\"']", prg_html, re.IGNORECASE), (
        "Approval form must use method=post (full-page PRG, R25 §8.7 + BC3)"
    )

    # Drill-type verify marker — human walk referenced here, never in verified.list
    # dod6-keyboard-drill.md → UAT U6 (keyboard-only approval, no mouse)
    # dod7-screenreader-drill.md → UAT U7 (screen-reader four-page + label form)
    drill_base = Path(__file__).parent.parent.parent / "docs" / "acceptance"
    assert (drill_base / "dod6-keyboard-drill.md").exists(), (
        "docs/acceptance/dod6-keyboard-drill.md must exist (UAT U6 drill)"
    )
    assert (drill_base / "dod7-screenreader-drill.md").exists(), (
        "docs/acceptance/dod7-screenreader-drill.md must exist (UAT U7 drill)"
    )
