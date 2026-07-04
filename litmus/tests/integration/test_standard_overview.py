"""Integration tests — standard-overview guard-checks page (M5-T05r).

TC-M5-1 (§8.4, R21): The standard-overview page renders a guard-checks list where
         each guard row carries current value / threshold / gap / source deep-link /
         next-actor.  An unmet κ row deep-links to the disagreement queue (§8.5).
         The full lifecycle diagram appears only as a static aria-hidden page-level
         legend with a text equivalent (never the primary status source).
         CLI refusal messages emit the same guard table via the same-source API (R21).

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.services.guard_checks'
(M5-T05 creates guard_checks.py, standard_overview.html, and routers/standards.py;
this file is the RED harness.)

Requirements: §8.4 (standard-overview guard-checks list); R21 (CLI+Web same-source API).
Source: spec-delta.md §R21; plan m5c-overview-audit.md M5-T05r.
Author: test-engineer, M5-T05r 2026-07-05.
Milestone: M5.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from litmus.api.routers.standards import router as standards_router  # RED anchor  # noqa: F401

# ---------------------------------------------------------------------------
# RED anchors — neither module exists until M5-T05 creates them.
# Collection fails with:
#   ModuleNotFoundError: No module named 'litmus.api.services.guard_checks'
# ALL tests in this module fail for the right reason (modules absent,
# not a test defect).
# ---------------------------------------------------------------------------
from litmus.api.services.guard_checks import compute_guard_checks  # RED anchor  # noqa: F401

# ---------------------------------------------------------------------------
# Deterministic fixture: one StandardVersion with all three guards.
# κ is deliberately below the 0.8 threshold (0.72) so the disagreement-queue
# deep-link assertion exercises the unmet-guard path (§8.5).
# judge P/R and sample_n are above threshold to isolate κ as the only unmet guard.
# ---------------------------------------------------------------------------

_FIXTURE_VERSION_ID = "00000000-0000-0000-0000-000000000002"

_FIXTURE_VERSION: dict = {
    "id": _FIXTURE_VERSION_ID,
    # κ guard — annotation agreement (below threshold to exercise §8.5 link)
    "kappa": 0.72,
    "kappa_threshold": 0.8,
    "kappa_source_link": "/label/disagreement?batch=batch-001",
    "kappa_next_actor": "annotation-lead",
    # judge P/R guard — calibration report (above threshold; guard passes)
    "judge_precision": 0.85,
    "judge_recall": 0.82,
    "judge_pr_threshold": 0.8,
    "judge_source_link": "/judge/calibration/cfg-001",
    "judge_next_actor": None,
    # sample n guard — labeling progress (below threshold; in-progress)
    "sample_n": 120,
    "sample_n_threshold": 246,
    "sample_source_link": "/sampling/plan/plan-001",
    "sample_next_actor": "sampling-lead",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_standards_app() -> FastAPI:
    """Minimal FastAPI app — only the standards router mounted for isolation."""
    app = FastAPI()
    app.include_router(standards_router)
    return app


# ---------------------------------------------------------------------------
# Guard-checks list structure: compute_guard_checks must return exactly three
# ordered rows — κ, judge P/R, sample n — each carrying the five required
# fields (value / threshold / gap / source_link / next_actor) per §8.4.
# ---------------------------------------------------------------------------


def test_compute_guard_checks_returns_three_guard_rows() -> None:
    """Given a fixture StandardVersion with κ, judge P/R, and sample n values,
    When compute_guard_checks is called,
    Then exactly three ordered rows are returned (one per guard).

    TC-M5-1 | §8.4 guard-checks list: κ, judge P/R, sample n | M5-T05r.
    """
    rows = compute_guard_checks(_FIXTURE_VERSION)
    assert len(rows) == 3, (  # noqa: PLR2004
        f"compute_guard_checks must return 3 rows (κ, judge P/R, sample n); got {len(rows)}"
    )


def test_each_guard_row_has_value_threshold_gap_source_link_next_actor() -> None:
    """Given a fixture StandardVersion,
    When compute_guard_checks is called,
    Then each row exposes value, threshold, gap, source_link, and next_actor.

    TC-M5-1 | §8.4 'current value / threshold / gap + source link + next-actor' | M5-T05r.
    """
    rows = compute_guard_checks(_FIXTURE_VERSION)
    required_keys = {"value", "threshold", "gap", "source_link", "next_actor"}
    for i, row in enumerate(rows):
        missing = required_keys - set(row)
        assert not missing, (
            f"Guard row {i} is missing keys {missing!r}; "
            "every row must carry value/threshold/gap/source_link/next_actor per §8.4"
        )


def test_guard_rows_cover_kappa_judge_pr_and_sample_n() -> None:
    """Given a fixture StandardVersion,
    When compute_guard_checks is called,
    Then the rows include guards keyed to kappa, judge_pr, and sample_n
    (three distinct provenance labels per §8.4).

    TC-M5-1 | §8.4 provenance labels: κ→annotation, judge→calibration, n→labeling | M5-T05r.
    """
    rows = compute_guard_checks(_FIXTURE_VERSION)
    guards = {r.get("guard") for r in rows}
    assert "kappa" in guards, (
        f"Guard rows must include 'kappa' guard; got guards={guards!r} per §8.4"
    )
    assert "judge_pr" in guards, (
        f"Guard rows must include 'judge_pr' guard; got guards={guards!r} per §8.4"
    )
    assert "sample_n" in guards, (
        f"Guard rows must include 'sample_n' guard; got guards={guards!r} per §8.4"
    )


def test_kappa_guard_gap_equals_value_minus_threshold() -> None:
    """Given a fixture with κ=0.72, threshold=0.8,
    When compute_guard_checks is called,
    Then the κ row gap equals value − threshold (= −0.08).

    TC-M5-1 | §8.4 gap = current value − threshold (provenance: κ→annotation) | M5-T05r.
    """
    rows = compute_guard_checks(_FIXTURE_VERSION)
    kappa_row = next(r for r in rows if r.get("guard") == "kappa")
    gap = kappa_row["gap"]
    expected = round(kappa_row["value"] - kappa_row["threshold"], 9)
    assert abs(gap - expected) < 1e-9, (
        f"κ guard gap must equal value−threshold ({expected:.4f}); got {gap!r}"
    )


# ---------------------------------------------------------------------------
# Disagreement-queue deep-link (§8.5):
# When κ is below threshold the κ row's source_link must point at the
# disagreement queue so a reviewer can action the failing annotator pairs.
# ---------------------------------------------------------------------------


def test_unmet_kappa_source_link_contains_disagreement_path() -> None:
    """Given a fixture with κ=0.72 (below 0.8 threshold),
    When compute_guard_checks is called,
    Then the κ row source_link contains '/label/disagreement'
    (deep-link to the disagreement queue per §8.4/§8.5).

    TC-M5-1 | §8.4 κ-unmet row → disagreement-queue deep-link | M5-T05r.
    """
    rows = compute_guard_checks(_FIXTURE_VERSION)
    kappa_row = next(r for r in rows if r.get("guard") == "kappa")
    link = kappa_row["source_link"]
    assert "/label/disagreement" in link, (
        f"Unmet κ source_link must point to the disagreement queue "
        f"(contain '/label/disagreement'); got {link!r} per §8.4/§8.5"
    )


# ---------------------------------------------------------------------------
# Overview page HTML rendering: GET /standards/{id}/overview must render guard
# rows as data-marked HTML elements so the template structure is machine-testable.
# ---------------------------------------------------------------------------


def test_overview_page_returns_200_with_guard_rows() -> None:
    """Given a fixture StandardVersion registered in the router,
    When GET /standards/{id}/overview is requested,
    Then HTTP 200 is returned and the HTML contains guard rows
    (data-guard='kappa', data-guard='judge_pr', data-guard='sample_n').

    TC-M5-1 | §8.4 overview page renders all three guard rows | M5-T05r.
    In RED state returns 404/500 (route absent); registers the expectation.
    """
    client = TestClient(_make_standards_app(), raise_server_exceptions=True)
    response = client.get(f"/standards/{_FIXTURE_VERSION_ID}/overview")
    assert response.status_code == 200, (
        f"GET /standards/{{id}}/overview must return 200; "
        f"got {response.status_code} (route absent in RED state)"
    )
    html = response.text
    for guard_key in ("kappa", "judge_pr", "sample_n"):
        assert f'data-guard="{guard_key}"' in html, (
            f"Overview page must render a '{guard_key}' guard row "
            f"(data-guard='{guard_key}') per §8.4"
        )


def test_overview_page_kappa_row_links_to_disagreement_queue() -> None:
    """Given a fixture StandardVersion with κ=0.72 (below threshold),
    When GET /standards/{id}/overview is requested,
    Then the rendered HTML contains a deep-link to the disagreement queue
    (href containing '/label/disagreement') for the unmet κ guard row.

    TC-M5-1 | §8.4 κ-unmet row deep-links to disagreement queue (§8.5) | M5-T05r.
    In RED state returns 404/500 (route absent); registers the expectation.
    """
    client = TestClient(_make_standards_app(), raise_server_exceptions=True)
    response = client.get(f"/standards/{_FIXTURE_VERSION_ID}/overview")
    assert response.status_code == 200, (
        f"GET /standards/{{id}}/overview must return 200; got {response.status_code}"
    )
    assert "/label/disagreement" in response.text, (
        "Unmet κ guard row on overview page must contain a deep-link to the "
        "disagreement queue (href with '/label/disagreement') per §8.4/§8.5"
    )


# ---------------------------------------------------------------------------
# Lifecycle diagram — static aria-hidden legend only (§8.4):
# The state-machine diagram MUST be rendered as a static page-level legend
# with aria-hidden='true' and a sibling text-equivalent element.
# It MUST NOT be the primary status source for any guard result.
# ---------------------------------------------------------------------------


def test_lifecycle_diagram_is_aria_hidden_with_text_equivalent() -> None:
    """Given a fixture StandardVersion,
    When GET /standards/{id}/overview is requested,
    Then the HTML contains aria-hidden='true' on the lifecycle diagram element
    AND a text-equivalent element (data-lifecycle-text or class 'lifecycle-text').

    TC-M5-1 | §8.4 'lifecycle diagram static aria-hidden w/ text equivalent only' | M5-T05r.
    In RED state returns 404/500 (route absent); registers the expectation.
    """
    client = TestClient(_make_standards_app(), raise_server_exceptions=True)
    response = client.get(f"/standards/{_FIXTURE_VERSION_ID}/overview")
    assert response.status_code == 200, (
        f"GET /standards/{{id}}/overview must return 200; got {response.status_code}"
    )
    html = response.text
    assert 'aria-hidden="true"' in html, (
        "Lifecycle diagram must carry aria-hidden='true'; it is a static legend, "
        "not the primary status source per §8.4"
    )
    has_text_equiv = (
        "data-lifecycle-text" in html or 'class="lifecycle-text"' in html
    )
    assert has_text_equiv, (
        "Lifecycle diagram must be accompanied by a text-equivalent element "
        "(data-lifecycle-text or class='lifecycle-text') per §8.4 a11y requirement"
    )


# ---------------------------------------------------------------------------
# CLI + Web same-source API (R21):
# GET /standards/{id}/overview?format=json returns the same guard rows that
# compute_guard_checks produces — no second state semantics.
# The CLI refusal path calls this endpoint; the guard table is identical to
# what the Web page renders.
# ---------------------------------------------------------------------------


def test_json_format_returns_same_guard_count_as_compute() -> None:
    """Given a fixture StandardVersion,
    When GET /standards/{id}/overview?format=json is called,
    Then the 'guards' key in the JSON response contains the same number
    of rows as compute_guard_checks returns (same-source API, R21).

    TC-M5-1 | R21 'CLI and Web MUST consume the same payload (no second state semantics)' | M5-T05r.
    In RED state returns 404/500 (route absent); registers the expectation.
    """
    client = TestClient(_make_standards_app(), raise_server_exceptions=True)
    response = client.get(
        f"/standards/{_FIXTURE_VERSION_ID}/overview",
        params={"format": "json"},
    )
    assert response.status_code == 200, (
        f"GET /standards/{{id}}/overview?format=json must return 200; "
        f"got {response.status_code} (route absent in RED state)"
    )
    data = response.json()
    assert "guards" in data, (
        "JSON payload must contain a 'guards' key per same-source API (R21)"
    )
    rows = compute_guard_checks(_FIXTURE_VERSION)
    assert len(data["guards"]) == len(rows), (
        f"JSON guard count ({len(data['guards'])}) must match "
        f"compute_guard_checks ({len(rows)}) — same-source API (R21)"
    )
