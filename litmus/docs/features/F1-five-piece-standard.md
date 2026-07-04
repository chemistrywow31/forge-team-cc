# F1 — Five-Piece Standard

**Requirements:** R7  
**Related:** R1, R5  
**CLI verbs:** `litmus std new` · `litmus std submit` · `litmus std approve` · `litmus std publish`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md) · [API Contract](../reference/api-contract.md)

---

## Capability Summary

A Litmus standard is assembled from five artifacts that must all exist before a StandardVersion
can be published:

| Artifact  | Purpose                                             | Who authors |
|-----------|-----------------------------------------------------|-------------|
| Policy    | Intent and scope of the evaluation standard         | Human SME   |
| Spec      | Dimension definitions with thresholds / weights     | Human SME (AI may draft) |
| Rubric    | Per-dimension scoring anchors (pass / fail labels)  | Human SME (AI may draft) |
| GoldenSet | Labeled ground-truth items for judge calibration    | Human SME only |
| Gate      | Statistical and sample-size parameters for the run  | Human Owner |

Ground truth is **always human-authored**. AI models may produce a `draft` Spec or Rubric
(entering state `draft` in the StandardVersion lifecycle), but they cannot advance it beyond
`in_review` — only a human Owner actor can make that transition (R7, implemented in
`standard_version_sm.py::_HUMAN_OWNER_REQUIRED`).

## RACI

| Decision point                    | Responsible | Accountable | Consulted | Informed |
|-----------------------------------|-------------|-------------|-----------|----------|
| Draft Spec / Rubric dimensions    | SME / AI    | Owner       | —         | Reviewer |
| Approve GoldenItem ground truth   | SME         | Owner       | —         | Reviewer |
| in_review → approved_direction    | Owner       | Owner       | Reviewer  | —        |
| Publish (baselined → published)   | Owner       | Owner       | Reviewer  | SME      |

AI occupies only Consulted; it is never Accountable or Approver (R7, §2.1, §2.2).

## Separation of Powers

The `approved_by ≠ produced_by` constraint is enforced at the database layer via a
`CHECK` constraint on the `approval` table, not a convention (R1). The `POST /approvals`
endpoint rejects a self-approval before reaching the state machine; the CLI `litmus std approve`
routes through the same guard (`record_approval_guarded` in `api/routers/approvals.py`).

## Approval Evidence Requirement

Every `litmus std approve` call (CLI or Web) must supply:

- `--version-token` — current fingerprint token
- `--receipt` — all blocker-level evidence receipt hashes (repeatable flag)
- `--attestation` — human attestation text

A missing receipt returns HTTP 422 naming the absent item (R5). There is no batch-approve
endpoint; each call approves exactly one subject (R5).

## Fingerprint Invalidation

When a StandardVersion's configuration fingerprint changes, all outstanding receipts for that
artifact are voided and any in-progress approval is dismissed (R6). The caller must obtain a
fresh receipt before re-submitting.
