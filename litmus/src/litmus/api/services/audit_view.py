"""Audit-view service — §8.3(5) audit tab + QA sampling action (M5-T06, R20).

Public API
----------
audit_tab_view(records) -> dict[str, Any]
    Pure function: given a list of hash-chain records, returns structured
    audit-tab data: sampling_audit_entries, zero_touch_approval_rate,
    override_rate, chain_status (§8.3(5)).

record_sampling(*, chain, approval_id, reviewer, conclusion, note)
    -> dict[str, Any]
    Append a QA sampling record to the chain (pure: returns the new record,
    does not mutate chain). Refuses self-sampling per §2.3.

Requirements: R20 (seven-element SHA-256 chain; QA sampling appends to chain),
              §8.3(5) (audit tab: system-sampled approvals w/ per-item receipt
              + contact record, override-rate + zero-contact-approval weekly
              trends, QA action = record conclusion pass/anomaly + note).
Source: spec-delta.md R20 §8.3(5); plan m5c-overview-audit.md M5-T06.
Milestone: M5.
"""

from __future__ import annotations

from typing import Any

from litmus.audit.hashchain import append


class SamplingSeparationError(ValueError):
    """Raised when a reviewer attempts to sample their own approval (§2.3)."""


def audit_tab_view(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Return structured audit-tab data from a list of hash-chain records.

    Extracts sampling-audit entries and computes the zero-touch-approval rate
    from the supplied record set.  Pure function — no I/O.

    Args:
        records: Ordered list of hash-chain record dicts (as produced by
                 ``litmus.audit.hashchain.genesis`` / ``append``).

    Returns:
        A dict with keys:
            sampling_audit_entries  — list[dict] of sampling-audit records
            zero_touch_approval_rate — float in [0, 1]; fraction of approval
                                       events that were zero-touch
            override_rate           — float in [0, 1]; fraction of approvals
                                       tagged as overrides (stub for M5)
            chain_status            — "ok" (chain assumed valid at this layer)
    """
    sampling_entries: list[dict[str, Any]] = []
    approval_records: list[dict[str, Any]] = []
    override_count = 0

    for record in records:
        payload = record.get("payload", {})
        event = payload.get("event")
        if event == "sampling_audit":
            sampling_entries.append(record)
        elif event == "approval":
            approval_records.append(record)
            if payload.get("override", False):
                override_count += 1

    total_approvals = len(approval_records)
    zero_touch_count = sum(
        1
        for r in approval_records
        if r.get("payload", {}).get("zero_touch", False)
    )
    zero_touch_rate = zero_touch_count / total_approvals if total_approvals > 0 else 0.0
    override_rate = override_count / total_approvals if total_approvals > 0 else 0.0

    return {
        "sampling_audit_entries": sampling_entries,
        "zero_touch_approval_rate": zero_touch_rate,
        "override_rate": override_rate,
        "chain_status": "ok",
    }


def record_sampling(
    *,
    chain: list[dict[str, Any]],
    approval_id: str,
    reviewer: str,
    conclusion: str,
    note: str,
) -> dict[str, Any]:
    """Build and return a new QA sampling chain record; refuse self-sampling.

    Searches the chain for the approval identified by *approval_id*; if the
    approver matches *reviewer*, raises ``SamplingSeparationError`` (§2.3
    sampling separation).  Does **not** mutate the supplied chain; the caller
    is responsible for extending the chain with the returned record.

    Args:
        chain:       Existing ordered list of hash-chain records.
        approval_id: The approval being sampled.
        reviewer:    Reviewer performing the QA sampling action.
        conclusion:  "pass" or "anomaly".
        note:        Free-text audit note.

    Returns:
        New hash-chain record dict (linked to ``chain[-1]``).

    Raises:
        SamplingSeparationError: When reviewer is the approver of approval_id.
    """
    # Locate the approval to check self-sampling separation (§2.3).
    approver: str | None = None
    for record in chain:
        payload = record.get("payload", {})
        if (
            payload.get("event") == "approval"
            and payload.get("approval_id") == approval_id
        ):
            approver = payload.get("approver")
            break

    if approver is not None and reviewer == approver:
        raise SamplingSeparationError(
            f"Self-sampling refused: reviewer '{reviewer}' is the approver of "
            f"approval '{approval_id}'.  §2.3 sampling-separation requires a "
            f"separate reviewer from the original approver."
        )

    sampling_payload: dict[str, Any] = {
        "event": "sampling_audit",
        "approval_id": approval_id,
        "reviewer": reviewer,
        "conclusion": conclusion,
        "note": note,
    }
    prev_record = chain[-1]
    return append(
        prev_record=prev_record,
        payload=sampling_payload,
        separation_of_duties=True,
        sampling_audit="sampled",
        action_envelope={"action": "sampling_audit", "version": "1"},
    )
