"""TC-M3-02, TC-M3-03: golden-set provenance business logic (R9, R7).

RED state: ModuleNotFoundError at collection — litmus.golden.provenance does
not exist yet (package litmus/golden/ is created in M3-T01).

Right failure reason per the plan: ModuleNotFoundError: No module named
'litmus.golden' — not a typo.

Requirements:
  R9 (spec-delta.md): provenance ∈ {production, expert, synthetic};
      synthetic share MUST be capped (default ≤40%); system MUST reject
      a set that would exceed the cap.
  R7 (spec-delta.md): ground truth MUST be human-authored; GoldenItem
      ground_truth writer is a human SME account, never an AI/service account.
Design: design.md §"Data model": golden_item(provenance ENUM NOT NULL, ground_truth);
        src/litmus/golden/provenance.py (M3-T01).
Milestone: M3 (plan/m3-goldenset-judge.md task M3-T01r).
"""

from __future__ import annotations

import pytest

# ----- These imports FAIL until M3-T01 creates src/litmus/golden/provenance.py -----
from litmus.golden.provenance import enforce_synthetic_cap, set_ground_truth  # noqa: E402


# ---------------------------------------------------------------------------
# TC-M3-02: synthetic ≤40% cap enforced (R9)
# ---------------------------------------------------------------------------


def test_synthetic_cap_41_percent_rejected() -> None:
    """TC-M3-02 — adding a synthetic item that would push the set past 40% is rejected (R9).

    Given:  a golden set where 4 of 10 items are synthetic (= 40% — at the cap boundary)
    When:   enforce_synthetic_cap() is called for a further synthetic item
    Then:   ValueError is raised whose message cites the ≤40% cap or the word 'synthetic';
            no exception is raised for a non-synthetic item (production / expert) from the
            same baseline, confirming the guard is provenance-specific.

    Boundary check: (current_synthetic + 1) / (current_total + 1) = 5/11 ≈ 45.5% > 0.40 → reject.
    """
    # --- rejection path ---
    with pytest.raises(ValueError) as exc_info:
        enforce_synthetic_cap(
            current_synthetic=4,
            current_total=10,
            adding_provenance="synthetic",
            cap=0.40,
        )
    msg = str(exc_info.value).lower()
    assert "40" in msg or "cap" in msg or "synthetic" in msg, (
        f"ValueError must mention the ≤40 % cap or 'synthetic'; got: {exc_info.value!r}"
    )

    # --- acceptance path: production item does not trigger the synthetic cap ---
    # (4 synthetic / 11 total = 36.4% — well under cap)
    enforce_synthetic_cap(
        current_synthetic=4,
        current_total=10,
        adding_provenance="production",
        cap=0.40,
    )  # must NOT raise


# ---------------------------------------------------------------------------
# TC-M3-03: ground_truth writer must be a human SME account (R7)
# ---------------------------------------------------------------------------


def test_ground_truth_writer_must_be_human_sme() -> None:
    """TC-M3-03 — AI/service account rejected as ground_truth writer; human SME accepted (R7).

    Given:  a GoldenItem whose ground_truth is being set
    When:   the writer account kind is 'ai' → ValueError raised
    And:    the writer account kind is 'service' → ValueError raised
    Then:   the writer account kind is 'human_sme' → accepted without exception

    R7 (spec-delta.md): ground truth MUST be human-authored; the writer is a
    human SME account, never an AI or service account.
    """
    ground_truth_text = "The assistant's response correctly identifies the main theme."

    # --- AI writer → rejected ---
    with pytest.raises(ValueError) as exc_info:
        set_ground_truth(ground_truth=ground_truth_text, author_kind="ai")
    msg = str(exc_info.value).lower()
    assert "human" in msg or "sme" in msg or "ai" in msg, (
        f"ValueError must cite human-only requirement; got: {exc_info.value!r}"
    )

    # --- service account writer → rejected ---
    with pytest.raises(ValueError):
        set_ground_truth(ground_truth=ground_truth_text, author_kind="service")

    # --- human SME writer → accepted (no exception) ---
    set_ground_truth(ground_truth=ground_truth_text, author_kind="human_sme")
    # Reaching here without exception is the pass condition.
