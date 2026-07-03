# UAT: litmus-impl-plan

One concrete yes/no question per requirement, each answerable by a human in <2 minutes, ordered by
risk (riskiest first). Ask one at a time at the UAT gate. The 7 DoD items (§9.6) form the backbone
(U1–U7); per-requirement checks follow. Each question cites the requirement it verifies.

## Backbone — Definition of Done (riskiest first)

- **U1 [R3, DoD 2] Hard-block, highest risk.** Push a deliberately degraded prompt that worsens a
  `non_negotiable` dimension, open the ChangeSet, and try every route to approve it. Is the ChangeSet
  stuck at `failed` with **no** approve/override control anywhere (CLI and Web)? YES/NO.
- **U2 [R5, R1, DoD 1] No-bypass approval.** Take a real standard from `draft` to `published`, then
  call approve once with a missing receipt and once with `approved_by = produced_by`. Are both
  rejected (422 naming the missing receipt; DB rejection for same-person), with the clean path
  succeeding only when receipt + attestation + distinct signer are present? YES/NO.
- **U3 [R20, DoD 5] Audit integrity.** Run `litmus audit export`, verify the SHA-256 chain with the
  standalone verifier, then alter one exported record and re-verify. Does verification pass clean and
  then fail exactly at the tampered link? YES/NO.
- **U4 [R18, DoD 3] Cross-model report.** Run one standard across two candidate models. Does one
  table show quality, cost, and latency columns plus a paired-difference conclusion (not two bare
  CIs)? YES/NO.
- **U5 [R17, DoD 4] Backtest.** Revise a rubric and attempt to publish. Is a 30-day historical replay
  report (flip rate + flip distribution + interception-rate change) produced and required before
  publish? YES/NO.
- **U6 [R25, DoD 6] Keyboard-only approval.** Complete inbox → view evidence → attestation →
  approve/return using only the keyboard. Did the entire flow work with no mouse? YES/NO.
- **U7 [R25, DoD 7] Screen-reader walkthrough.** With a screen reader, walk the four pages + label
  form. Are diff add/del, PASS/FAIL verdicts, guard status, and async-completion announcements all
  perceivable without relying on color? YES/NO.

## Per-requirement checks (grouped; risk-descending within group)

- **U8 [R6]** Change a fingerprint on an item with a pending approval. Are its receipts voided and the pending approval dismissed? YES/NO.
- **U9 [R2]** Attempt an illegal StandardVersion jump (e.g. `approved_direction`→`published` directly). Is it refused and the state unchanged? YES/NO.
- **U10 [R4]** Trigger a general-dimension `degraded` ChangeSet. Does override require Owner+Reviewer dual-sign, with the second signer's reason committed before the first's is revealed, all logged to the audit chain and sampling list? YES/NO.
- **U11 [R14]** Compare two configs side-by-side and inspect a slice with n<100. Is the comparison shown only as a paired Δ+CI column (no two bare adjacent CIs), and does the small slice use bootstrap? YES/NO.
- **U12 [R23]** Open a Run report. Are per-non_negotiable-slice verdicts on top and the aggregate collapsed at the end, titled "navigation only, not the decision basis"? YES/NO.
- **U13 [R11]** Request scoring from an uncalibrated judge, then change a calibrated judge's prompt and request scoring. Are both refused until calibration/recalibration meets P/R? YES/NO.
- **U14 [R12]** Configure a judge call at temperature 0.5. Is it refused/clamped to the 0–0.1 lock? YES/NO.
- **U15 [R13]** Declare a prompt diff. Does a ChangeSet open and dispatch a full regression vs the current Baseline with a paired-difference result? YES/NO.
- **U16 [R16]** Start regression on a small diff. Does the smoke slice run first, full only on smoke pass, and is a cost figure visible on the report? YES/NO.
- **U17 [R15]** Simulate a silent provider upgrade. Does the weekly canary flag a drift and raise a regression trigger? YES/NO.
- **U18 [R8]** Label a set to κ=0.75 and try to promote to gold; also check the second annotator's labels are hidden while labeling. Is promotion blocked at κ<0.8 and blindness enforced server-side? YES/NO.
- **U19 [R9]** Push synthetic share to 41% and add another synthetic item. Is it rejected citing the ≤40% cap? YES/NO.
- **U20 [R10]** Submit a near-duplicate golden item. Is it flagged by contamination screening (embedding + memorization) rather than silently admitted? YES/NO.
- **U21 [R7]** Have AI draft a Spec; try to advance it past `in_review` without a human Owner. Is it blocked, and is ground_truth writable only by a human SME account? YES/NO.
- **U22 [R19]** Compare two runs with different fingerprints. Is it refused with a fingerprint component diff + suggested action? YES/NO.
- **U23 [R21]** Perform one guarded action via CLI and via Web. Is the same API/DB guard applied with identical outcome and same payload? YES/NO.
- **U24 [R22]** On a report page showing a running Run, look for an abort control. Is the page read-only with abort available only via `litmus run abort`? YES/NO.
- **U25 [R24]** Open an SME signed link, submit a label, then try to edit it. Is post-submit append-only (correction via new round), and does the disagreement queue open κ-failing dimensions first after batch close? YES/NO.
- **U26 [R26]** Let an approval item arrive and a week pass with unresolved items. Is an email deep-link to the single item sent, plus a weekly pending digest? YES/NO.

## Notes
- U21–U26 and U18–U20 require the synthetic worked-example standard (phase-1 D-4); the real first
  standard is an owner build-time input, so U1–U5 on real content run once the owner supplies it.
