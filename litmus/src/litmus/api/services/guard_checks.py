"""Guard-checks service — §8.4 standard-overview page (M5-T05, R21).

Public API
----------
compute_guard_checks(version) -> list[dict[str, Any]]
    Pure function: given a StandardVersion dict, returns ordered guard rows
    (κ, judge P/R, sample n) each carrying value / threshold / gap /
    source_link / next_actor per §8.4.
    Same payload the CLI refusal path and the Web overview page consume (R21).

Requirements: §8.4 (guard-checks list); R21 (CLI+Web same-source API).
Source: spec-delta.md §R21; design.md §"Approach" SSR;
plan m5c-overview-audit.md M5-T05.
Milestone: M5.
"""

from __future__ import annotations

from typing import Any


def compute_guard_checks(version: dict[str, Any]) -> list[dict[str, Any]]:
    """Return ordered guard-check rows for a StandardVersion.

    Three rows are always returned — κ (annotation agreement), judge P/R
    (calibration report), and sample n (labeling progress) — matching the
    §8.4 guard-checks list.  Each row carries:

        guard       (str)        guard identifier
        label       (str)        human-readable guard name
        value       (float|int)  current measured value
        threshold   (float|int)  acceptance threshold
        gap         (float)      value − threshold (negative = unmet)
        source_link (str)        provenance deep-link
        next_actor  (str|None)   team responsible if guard is unmet
        met         (bool)       True when value ≥ threshold

    The source_link for the κ guard should already point to the disagreement
    queue (§8.5) when the version is below threshold — the caller (API/DB
    layer) supplies the appropriate link; this function does not conditionally
    rewrite it.

    Args:
        version: StandardVersion data dict containing guard field values.

    Returns:
        List of three guard-row dicts, ordered [kappa, judge_pr, sample_n].
    """
    rows: list[dict[str, Any]] = []

    # --- κ guard (annotation agreement, §8.4) --------------------------------
    kappa = float(version.get("kappa", 0.0))
    kappa_threshold = float(version.get("kappa_threshold", 0.8))
    kappa_gap = round(kappa - kappa_threshold, 9)
    rows.append(
        {
            "guard": "kappa",
            "label": "Annotation Agreement (κ)",
            "value": kappa,
            "threshold": kappa_threshold,
            "gap": kappa_gap,
            "source_link": version.get("kappa_source_link", "/label/disagreement"),
            "next_actor": version.get("kappa_next_actor"),
            "met": kappa >= kappa_threshold,
        }
    )

    # --- judge P/R guard (calibration report, §8.4) --------------------------
    judge_precision = float(version.get("judge_precision", 0.0))
    judge_recall = float(version.get("judge_recall", 0.0))
    judge_pr_value = min(judge_precision, judge_recall)
    judge_pr_threshold = float(version.get("judge_pr_threshold", 0.8))
    judge_pr_gap = round(judge_pr_value - judge_pr_threshold, 9)
    rows.append(
        {
            "guard": "judge_pr",
            "label": "Calibration Report (P/R)",
            "value": judge_pr_value,
            "threshold": judge_pr_threshold,
            "gap": judge_pr_gap,
            "source_link": version.get("judge_source_link", "/judge/calibration"),
            "next_actor": version.get("judge_next_actor"),
            "met": judge_pr_value >= judge_pr_threshold,
        }
    )

    # --- sample n guard (labeling progress, §8.4) ----------------------------
    sample_n = int(version.get("sample_n", 0))
    sample_n_threshold = int(version.get("sample_n_threshold", 246))
    sample_n_gap = float(sample_n - sample_n_threshold)
    rows.append(
        {
            "guard": "sample_n",
            "label": "Labeling Progress (n)",
            "value": sample_n,
            "threshold": sample_n_threshold,
            "gap": sample_n_gap,
            "source_link": version.get("sample_source_link", "/sampling/plan"),
            "next_actor": version.get("sample_next_actor"),
            "met": sample_n >= sample_n_threshold,
        }
    )

    return rows
