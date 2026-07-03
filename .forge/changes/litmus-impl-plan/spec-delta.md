# Spec Delta: litmus-impl-plan

Greenfield system (no living Litmus spec under `.forge/specs/` — verified). Entire requirement set
is `## ADDED`; no MODIFIED/REMOVED. Source of truth: `litmus-system-spec.md` v0.2 (2026-07-04).
Requirements are observable behaviors of the **Litmus system to be built**; implementation nouns
live in `design.md`. Every MUST carries ≥1 Given/When/Then scenario with an external oracle.

Requirement id scheme: R{n}. Grouped by capability; group headers are navigational only.

## ADDED

### Group A — Enforcement core (separation of powers + state machines)

#### R1 (MUST) Duty separation is a database constraint, not a convention
The system MUST reject any approval where `approved_by = produced_by` at the DB layer, and MUST tag
audit artifacts `separation_of_duties: false` when a single-person org cannot separate. (§2.1, §2.3)
- Scenario: Given a StandardVersion produced by user U, When U attempts to approve it, Then the DB write is rejected and no `published`/`approved` transition occurs.
- Scenario: Given a 1-person deployment, When any approval is recorded, Then its audit record carries `separation_of_duties: false` and `sampling_audit: none`.

#### R2 (MUST) StandardVersion lifecycle forbids skipping states
The system MUST allow StandardVersion transitions only along the §4.1 graph
(draft→in_review→approved_direction→calibrating→baselined→published→superseded|retired), with every
guard computed by the system (κ from labels, judge P/R from calibration Run, sample n from plan),
never asserted by a human. (§4.1, F2)
- Scenario: Given a StandardVersion in `approved_direction`, When a caller requests transition directly to `published`, Then the request is rejected (illegal transition) and the state is unchanged.
- Scenario: Given `calibrating` with κ=0.7, When promotion to `baselined` is attempted, Then the guard fails (κ<0.8) and the state stays `calibrating`.

#### R3 (MUST) A non_negotiable regression failure is terminal — no override branch exists
When any `non_negotiable` dimension regresses in a ChangeSet regression, the system MUST move it to
`failed` (terminal) with no transition, endpoint, or UI control that reaches `approved`. (§3, §4.2)
- Scenario: Given a ChangeSet whose regression shows a non_negotiable dimension degraded, When any actor attempts to approve/override it, Then no approve path is offered and the only exit is a new corrected ChangeSet.

#### R4 (MUST) General-dimension degradation requires dual-sign override with trace
When only general (non-`non_negotiable`) dimensions degrade, the system MUST require Owner+Reviewer
dual-sign override, record the full trace, and add it to the sampling-audit list; the second signer
MUST commit an independent reason before the first signer's reason is revealed (commit-then-reveal).
(§4.2, §8.3)
- Scenario: Given a `degraded` ChangeSet, When only the first signer has signed, Then it cannot reach `approved`.
- Scenario: Given the second signer signs, When they submit, Then their reason is captured before the first signer's reason is unlocked, and both plus the override enter the audit chain and sampling list.

#### R5 (MUST) Approval requires an evidence receipt; batch approval does not exist
Every approve endpoint (CLI and Web, same API) MUST require `version_token + receipts[] (all
blocker-level evidence) + attestation`; a missing item MUST return HTTP 422 naming the missing
receipt. No batch-approve endpoint MAY exist. (§4.2, §8.3, §8.6, DoD 1)
- Scenario: Given an approve call lacking a required receipt, When it is submitted via CLI or Web, Then the API returns 422 naming the missing receipt and no approval is recorded.
- Scenario: Given the API surface, When it is enumerated, Then no endpoint accepts more than one approval id per call.

#### R6 (MUST) Fingerprint change invalidates receipts and dismisses in-flight approvals
When a configuration fingerprint changes, the system MUST void all outstanding receipts for the
affected artifact and dismiss any in-progress approval (stale-review dismissal). (§3, §4.2, §8.3)
- Scenario: Given a pending approval holding receipt r for fingerprint f, When the fingerprint changes to f', Then r is voided, the pending approval is dismissed, and a fresh receipt is required.

### Group B — Standard & golden-set governance

#### R7 (MUST) Five-piece standard: AI drafts, human finalizes; AI never approves
The system MUST support the Policy→Spec→Rubric→GoldenSet→Gate artifact set where AI may draft
(Consulted) but MUST NOT occupy Accountable/Approver; ground truth MUST be human-authored. (§1.2 F1, §2.1, §2.2)
- Scenario: Given AI drafts a Spec dimension set, When the draft is created, Then it enters `draft` and cannot self-advance past `in_review` without a human Owner sign-off.
- Scenario: Given a GoldenItem, When its ground_truth is set, Then the writer is a human SME account, never an AI/service account.

#### R8 (MUST) Golden set promotion gated on κ≥0.8 with server-controlled blind dual annotation
The system MUST require ≥2 human annotators, control blind assignment and dual dispatch server-side,
compute κ only at batch boundaries, and block silver→gold promotion until κ≥0.8. (§1.2 F3, §8.5)
- Scenario: Given a golden set labeled by 2 SMEs with κ=0.75, When promotion to gold is attempted, Then it is blocked with κ shown against the 0.8 threshold.
- Scenario: Given two annotators on one set, When one is labeling, Then the server does not expose the other annotator's labels (blind).

#### R9 (MUST) Provenance mandatory; synthetic capped; ground truth human-only
Every GoldenItem MUST carry provenance ∈ {production, expert, synthetic}; synthetic share MUST be
capped (default ≤40%); the system MUST reject a set exceeding the cap. (§3, §1.2 F3, §10)
- Scenario: Given a set at 41% synthetic items, When a further synthetic item is added, Then the system rejects it citing the ≤40% cap.

#### R10 (MUST) New golden items pass contamination screening
The system MUST screen new items for contamination (embedding similarity + memorization probe)
before admission and reject/flag matches. (§5.1)
- Scenario: Given a new item near-duplicate of an existing baseline item, When it is submitted, Then the contamination check flags it and it is not silently admitted.

### Group C — Judge instrumentation & statistics

#### R11 (MUST) Judge scores nothing until calibration passes; version change forces recalibration
The system MUST block all scoring by a JudgeConfig until its calibration report meets the P/R
threshold, MUST pin the judge version, and MUST force meta-regression recalibration on any
judge model/prompt/param change before scoring resumes. (§1.2 F4, §5.1, §5.2)
- Scenario: Given an uncalibrated JudgeConfig, When a scoring Run is requested, Then it is refused pending calibration.
- Scenario: Given a calibrated judge whose prompt changes, When scoring is requested, Then it is refused until recalibration meets P/R.

#### R12 (MUST) Judge temperature locked to 0–0.1
The system MUST reject or clamp any judge invocation with temperature outside 0–0.1. (§5.2)
- Scenario: Given a judge call configured at temperature 0.5, When it is dispatched, Then the system refuses it (out of the 0–0.1 lock).

### Group D — Regression gate & statistical discipline (the heart)

#### R13 (MUST) Any tracked change triggers full regression + paired difference vs current baseline
A change to any of prompt/model/rubric/judge/dataset MUST open a ChangeSet, run full regression
against the current Baseline, and evaluate with a paired difference test. (§4.2, §5.1)
- Scenario: Given a prompt diff is declared, When the ChangeSet opens, Then a full regression Run vs the current Baseline is dispatched and a paired difference result is produced.

#### R14 (MUST) Statistical gates are hard-wired
The system MUST use paired difference comparison, MUST forbid overlapping-CI comparison, MUST decide
the gate on per-slice verdicts (aggregate is navigation-only), MUST use n≈246 default sample plan
(n<100 → bootstrap), MUST attach a confidence interval to every reported score, and MUST apply
K-resampling (default K=3). (§5.2)
- Scenario: Given two configs compared side-by-side, When results render, Then a paired Δ column with CI and significance is the sole comparison-bearing column and no two bare CIs are shown as the comparison.
- Scenario: Given a slice with n=80, When it is analyzed, Then the system uses bootstrap rather than the normal-approximation path.

#### R15 (MUST) Weekly canary detects silent provider upgrades
The system MUST run a weekly canary and flag a fingerprint/behavior drift as a model-change trigger.
(§5.1, §10 judge drift)
- Scenario: Given a provider silently upgrades a model, When the weekly canary runs, Then a drift is flagged and a regression trigger is raised.

#### R16 (MUST) Layered triggering: smoke before full, cost always visible
The system MUST run a smoke slice first for small diffs and proceed to full regression only on
smoke pass, and MUST surface cumulative cost on every report. (§10, §5.2)
- Scenario: Given a small diff, When regression starts, Then the smoke slice runs first and the full run starts only after it passes.
- Scenario: Given any Run report, When it is viewed, Then a cost figure is present.

### Group E — Backtest, cross-model, baseline ledger, audit

#### R17 (MUST) Standard revision produces a mandatory impact replay report before publish
On entering `approved_direction`, before publish, the system MUST produce an impact replay over the
last N days (default 30) of production output scored by old and new standards, reporting flip rate,
flip distribution, and interception-rate change. (§5.3, §1.2 F6, DoD 4)
- Scenario: Given a standard revision in `approved_direction`, When publish is attempted without the replay report, Then publish is blocked until the 30-day replay is produced.

#### R18 (MUST) Cross-model measurement yields a quality/cost/latency table with paired conclusion
Running one standard across candidate models MUST produce a single table with quality, cost, and
latency columns plus a paired difference conclusion. (§1.2 F7, §5.1 rule 8, DoD 3)
- Scenario: Given a model swap evaluated against a standard, When the report renders, Then quality/cost/latency appear in one table with a paired difference verdict.

#### R19 (MUST) Baseline ledger is append-only; cross-fingerprint compare is refused
Each published fingerprint MUST map to a frozen Baseline result set; all comparisons MUST trace to
the ledger; a cross-fingerprint comparison MUST be refused with a component diff (what changed) and
a suggested action. (§5.4, §3, §8.4)
- Scenario: Given two runs with different fingerprints, When a direct score comparison is requested, Then it is refused with a fingerprint component diff and a suggested action (rebuild baseline / open ChangeSet).

#### R20 (MUST) Audit trail: seven-element records, append-only SHA-256 chain, independently verifiable
Every governance action and every eval Run MUST append a seven-element audit record hash-linked to
the prior record (SHA-256); `litmus audit export` MUST emit a chain any third party can verify
without the live system. (§1.2 F8, §5.4, §8.2, DoD 5)
- Scenario: Given a sequence of actions, When `litmus audit export` runs and one record is tampered, Then independent chain verification fails at the tampered link.

### Group F — Interfaces (CLI-first, four Web pages, one label form, a11y)

#### R21 (MUST) CLI is first-class; no defense gap between CLI and Web; single source payloads
Every Web screen MUST expose its equivalent CLI command and fingerprint (copy-to-reproduce); all
enforcement MUST sit at the API/DB layer so CLI and Web have no defense difference; CLI and Web MUST
consume the same payload (no second state semantics). (§8.1, §8.6)
- Scenario: Given any guarded action, When attempted via CLI and via Web, Then the same API/DB guard applies with identical outcome.

#### R22 (MUST) Report pages are read-only; run abort is CLI-only
Report pages MUST be read-only; the only write surfaces are the approval inbox and the label form;
mid-run abort MUST be a CLI action, absent from report pages. (§8.1, §8.4)
- Scenario: Given a running Run shown on a report page, When a user seeks to abort it there, Then no abort control exists and abort is only `litmus run abort <id>`.

#### R23 (MUST) Run report is verdict-first; aggregate is collapsed and labeled non-decisional
The Run report MUST present per-non_negotiable-slice×dimension verdicts first (paired conclusion +
effect size + verdict stamp), then anomalies, then the full matrix with the aggregate row moved to
the end, collapsed, titled "aggregate (navigation only, not the decision basis)". (§8.4, §5.2)
- Scenario: Given a Run report, When it renders, Then the aggregate score is collapsed at the end labeled navigation-only and the per-slice verdicts lead.

#### R24 (MUST) SME label form: signed link, blind/dual server-controlled, append-only, disagreement queue
The label form MUST be reachable via a signed capability link (no CLI/SSO for SMEs), keep dual/blind
control server-side, allow pre-submit edit but be append-only after submit, and open a disagreement
queue (κ-failing dimensions first) after batch close. (§8.5)
- Scenario: Given an SME opens their signed link, When they submit a label, Then it is append-only thereafter and corrections go through a new round.
- Scenario: Given a batch closes with a κ-failing dimension, When the disagreement queue opens, Then that dimension's dual labels appear side-by-side with rubric anchors.

#### R25 (MUST) Accessibility: WCAG 2.2 AA + WAI-ARIA APG as acceptance, not best-effort
The UI MUST meet WCAG 2.2 AA + APG: diff uses prefix+shading+icon (not color alone), verdicts use
text+icon+color triple-encoding (regression = value+▼), async completion announces via
`aria-live=polite`, all approval-class actions are full-page PRG, and no enable condition depends on
scroll position or dwell time. (§8.7, DoD 6, DoD 7)
- Scenario: Given a keyboard-only user, When they go inbox→evidence→attestation→approve/return, Then the whole flow completes without a mouse.
- Scenario: Given a screen-reader user on the four pages + label form, When diff add/del, verdicts, guard status, and async completion occur, Then each is perceivable via text/ARIA, not color alone.

#### R26 (MUST) Notification: email deep-link minimum, event-driven, weekly pending digest
The system MUST maintain an event table (approval arrived / replay ready / cooldown expired / SLA
overdue) driving at minimum an email deep-link to the specific inbox item, plus a weekly
unresolved-item digest. (§8.3, §12 D-4)
- Scenario: Given an approval item arrives, When the event fires, Then an email with a deep-link to that single inbox item is sent.
- Scenario: Given items remain unresolved for a week, When the digest job runs, Then a pending-items digest is sent.

## Binding constraints (fixed decisions — do not reopen; rationale + oracle)

- BC1 **PostgreSQL 16** — transactional consistency + JSONB spec storage + queue table
  (`FOR UPDATE SKIP LOCKED`) + DB-level `approved_by≠produced_by` + append-only hash chain. Owner
  ruling 2 upheld §7 over an initial MongoDB lean. Oracle: schema uses these features.
- BC2 **Python 3.12 + FastAPI + Pydantic** — team ecosystem + LLM SDK weight (§7, owner ruling 5).
- BC3 **SSR (FastAPI + Jinja/htmx) + per-page JS island escape hatch**; approval-class actions
  full-page PRG; async progress by polling (5s+backoff, stop at terminal), explicitly not SSE
  (D-3 ruled in v0.2, §7, §12).
- BC4 **D-1 internal-first**; schema reserves a tenant key; no multi-tenant/SSO/RBAC in MVP (§1.3, §12).
- BC5 **D-2 single VM (managed PaaS) + Docker Compose**; no k8s/Kafka/RabbitMQ/vector DB (§6.2, §12).
- BC6 **D-4 email deep-link is the minimum notification channel and a deployment precondition**,
  not optional (§8.3, §12).
- BC7 **Project root `litmus/`** (subdir of this repo; owner ruling 3).
- BC8 **Monolith + Runner workers + Postgres queue table + FS/object store**; thin Runner core
  (<300 lines) + Provider Adapter; scipy + custom paired/bootstrap modules (§6.2, §7).

## Open questions (for the spec HUMAN GATE — F-5 residuals, defaulted not blocking)

1. **Script depth** — default (phase-1 D-20260704-3): startup + docker scripts ship as runnable
   *skeletons* + task specs; the build team finalizes against the emerged `litmus/` layout. Confirm
   the owner does not expect fully-polished committed scripts in this planning package.
2. **First-standard content / golden ground truth** — default (D-20260704-4): the package specifies
   the machinery and ships a *synthetic worked example* for tests; the real first standard (§11 Q4,
   owner's highest-frequency use case) and its human ground truth are owner build-time inputs.
   Confirm the owner will supply the first real standard at build start.
3. **ROI table (§11 Q1)** — owner's real traffic + incident-cost figures are a pre-release business
   input, out of this package's scope (F-6). Noted for the release gate, not planning.
