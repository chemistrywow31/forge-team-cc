# Test Cases: litmus-impl-plan

Planning-phase seed (2026-07-04). Status = PLANNED for every row: no test code has been written
and no RED run has executed. Build-phase tasks convert each row to RED (written + confirmed
failing) then GREEN (passing). Drills are human-executed; they never become GREEN in the
automated suite.

Source mappings: `spec-delta.md` (R1–R26, BC1–BC8) × `uat.md` (U1–U26) × `design.md`
(source tree) × `plan/roadmap.md` (milestone homing per §4 and §5). All test file paths are
relative to `litmus/` (BC7 project root).

## GAPS

None. All R1–R26 have ≥1 automated case. All U1–U26 have a corresponding drill case.
Verified: coverage table below confirms every requirement id in the left column has at least
one TC row with a non-drill type. Structural invariants (approved_by≠produced_by, no-override
transition for non_negotiable, receipt-guard 422) each carry a dedicated structural test as
required.

---

## Registry

Columns: TC-id | Req-id(s) | Scenario (Given / When / Then) | Test file::function | Type | Milestone | Status

### M1 — Domain + state machines + RACI(DB) + CLI skeleton

| TC | Req | Scenario | Test (file::name) | Type | Milestone | Status |
|----|-----|----------|--------------------|------|-----------|--------|
| TC-001 | R1 | Given an approval row where approved_by = produced_by, When the DB write is attempted, Then the CHECK constraint rejects it and no state transition occurs | `tests/integration/test_db_constraints.py::test_same_person_approval_db_rejected` | integration | M1 | RED — `RuntimeError: alembic upgrade head failed: No 'script_location' key found in configuration` (alembic.ini absent; M1-T02r 2026-07-04) |
| TC-002 | R1 | Given a 1-person deployment records any approval, When the audit record is written, Then it carries separation_of_duties:false and sampling_audit:none | `tests/integration/test_db_constraints.py::test_single_person_org_audit_tag` | integration | M1 | RED — `RuntimeError: alembic upgrade head failed: No 'script_location' key found in configuration` (alembic.ini absent; M1-T02r 2026-07-04) |
| TC-066 | R1 | Given the M1 baseline migration (rev 0001) runs, When DB tables are introspected at that revision, Then exactly the 14 M1-owned tables exist and none of the 4 downstream-owned tables (golden_set, golden_item, judge_calibration, event) are present | `tests/integration/test_db_constraints.py::test_m1_tables_present_and_downstream_tables_absent` | integration | M1 | GREEN — 3/3 passed; pinned to alembic rev 0001 per D-B4 (2026-07-04) |
| TC-003 | R2 | Given a StandardVersion in approved_direction, When a caller requests transition directly to published, Then the state machine rejects it and state is unchanged | `tests/unit/statemachine/test_standard_version_sm.py::test_illegal_transition_approved_direction_to_published` | unit | M1 | RED — `ModuleNotFoundError: No module named 'litmus.statemachine'` (statemachine module absent; M1-T03r 2026-07-04) |
| TC-004 | R2 | Given a StandardVersion in calibrating with κ=0.7, When promotion to baselined is attempted, Then the guard fails (κ<0.8) and state remains calibrating | `tests/unit/statemachine/test_standard_version_sm.py::test_kappa_guard_blocks_baselined` | unit | M1 | RED — `ModuleNotFoundError: No module named 'litmus.statemachine'` (statemachine module absent; M1-T03r 2026-07-04) |
| TC-005 | R21 | Given a guarded action (e.g. approve), When attempted via CLI and via Web, Then the identical API/DB guard applies and the outcome is the same for both | `tests/integration/test_cli_web_parity.py::test_guarded_action_identical_outcome_cli_and_web` | integration | M1 | RED — `ModuleNotFoundError: No module named 'litmus.cli'` (CLI skeleton absent; API half passes; M1-T05r 2026-07-04) |

### M2 — Runner + Adapter + fingerprint + Baseline ledger

| TC | Req | Scenario | Test (file::name) | Type | Milestone | Status |
|----|-----|----------|--------------------|------|-----------|--------|
| TC-FP-1 | R6/R19 | Given the same 7 §3 components, When fingerprint() is called twice, Then both calls return an identical non-empty string | `tests/unit/test_fingerprint.py::test_fingerprint_same_components_returns_same_hash` | unit | M2 | RED — `ModuleNotFoundError: No module named 'litmus.runner'` (fingerprint module absent; M2-T01r 2026-07-04) |
| TC-FP-2 | R6/R19 | Given the 7 base components with exactly one component changed, When fingerprint() is called, Then the result differs from the base hash (parametrized: 7 cases, one per §3 component) | `tests/unit/test_fingerprint.py::test_fingerprint_single_component_change_produces_different_hash[<key>]` | unit | M2 | RED — `ModuleNotFoundError: No module named 'litmus.runner'` (fingerprint module absent; M2-T01r 2026-07-04) |
| TC-FP-3 | R19 | Given a judge_config (or target_config) row present with fingerprint F, When a second row with the same F is inserted, Then an IntegrityError is raised and no duplicate is persisted | `tests/integration/test_config_fingerprint_unique.py::test_duplicate_judge_config_fingerprint_raises_integrity_error` + `::test_duplicate_target_config_fingerprint_raises_integrity_error` | integration | M2 | RED — `ModuleNotFoundError: No module named 'litmus.runner'` (fingerprint module absent; M2-T01r 2026-07-04) |
| TC-006 | R5 | Given an approve call that omits a required blocker-level receipt, When it is submitted via the API, Then the response is HTTP 422 naming the missing receipt and no approval is recorded | `tests/integration/test_approvals_api.py::test_missing_receipt_returns_422_with_name` | integration | M2 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.approvals'` (routers absent; M2-T05r 2026-07-04) |
| TC-007 | R5 | Given the full API surface, When it is enumerated, Then no endpoint accepts more than one approval id per call (no batch-approve route exists) | `tests/integration/test_approvals_api.py::test_no_batch_approve_endpoint_exists` | integration | M2 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.approvals'` (routers absent; M2-T05r 2026-07-04) |
| TC-008 | R6 | Given a pending approval holding receipt r for fingerprint f, When the fingerprint changes to f-prime, Then r is voided, the pending approval is dismissed, and a fresh receipt is required | `tests/integration/test_receipts.py::test_fingerprint_change_voids_receipts_and_dismisses_approval` | integration | M2 | RED — `ModuleNotFoundError: No module named 'litmus.runner.receipts'` (runner.receipts absent; M2-T06r 2026-07-04) |
| TC-009 | R19 | Given two runs with different configuration fingerprints, When a direct score comparison is requested, Then the system refuses it with a component diff payload and a suggested action (rebuild baseline / open ChangeSet) | `tests/integration/test_baseline.py::test_cross_fingerprint_compare_refused_with_diff` | integration | M2 | PLANNED |
| TC-R19-a | R19 | Given a baseline row is present in the ledger, When an UPDATE is attempted, Then the DB rejects it. Given a baseline row is present in the ledger, When a DELETE is attempted, Then the DB rejects it (append-only) | `tests/integration/test_baseline_append_only.py::test_baseline_update_rejected_by_db` + `::test_baseline_delete_rejected_by_db` | integration | M2 | RED — `Failed: DID NOT RAISE <class 'sqlalchemy.exc.DBAPIError'>` (no append-only guard; M2-T02r 2026-07-04) |
| TC-R19-b | R19 | Given two runs with differing fingerprints (≥1 §3 component changed), When compare_fingerprints is called, Then a refusal payload {component_diff, suggested_action} is returned naming each changed component + a valid suggested_action of rebuild-baseline or open-ChangeSet (parametrised over 5 components) | `tests/integration/test_cross_fingerprint_refusal.py::test_cross_fingerprint_compare_refused_with_component_diff[model_id\|prompt\|rubric_version\|dataset_version\|judge_fingerprint]` | integration | M2 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.baseline'` (no refusal path; M2-T02r 2026-07-04) |

### M3 — Golden-set governance + Judge calibration + label form

| TC | Req | Scenario | Test (file::name) | Type | Milestone | Status |
|----|-----|----------|--------------------|------|-----------|--------|
| TC-M3-01 | R9 | Given the golden_item table with provenance NOT NULL, When INSERT is attempted with provenance=NULL, Then IntegrityError is raised and no row is persisted | `tests/unit/test_golden_schema.py::test_golden_item_provenance_null_raises_integrity_error` | unit | M3 | RED — `ImportError: cannot import name 'GoldenItem' from 'litmus.db.models'` (GoldenSet/GoldenItem absent; M3-T01r 2026-07-04) |
| TC-M3-02 | R9 | Given a golden set where 4 of 10 items are synthetic (=40%), When enforce_synthetic_cap() is called for a further synthetic item, Then ValueError is raised citing the ≤40% cap | `tests/unit/test_provenance.py::test_synthetic_cap_41_percent_rejected` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden'` (golden package absent; M3-T01r 2026-07-04) |
| TC-M3-03 | R7 | Given a GoldenItem ground_truth is being set, When the writer account kind is 'ai' or 'service', Then ValueError is raised; when 'human_sme', it is accepted | `tests/unit/test_provenance.py::test_ground_truth_writer_must_be_human_sme` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden'` (golden package absent; M3-T01r 2026-07-04) |
| TC-M3-04 | R11 | Given an uncalibrated JudgeConfig (no passing calibration in judge_calibration for this fingerprint), When assert_scorable(fingerprint, passing_calibrations=frozenset()) is called, Then CalibrationRequired is raised and scoring is blocked | `tests/unit/test_judge_calibration.py::test_uncalibrated_judge_refuses_scoring_run` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.judge'` (judge package absent; M3-T02r 2026-07-04) |
| TC-M3-05 | R11 | Given an old JudgeConfig fingerprint with a passing calibration and a new fingerprint (prompt changed), When assert_scorable(new_fp, passing_calibrations=frozenset([old_fp])) is called, Then CalibrationRequired is raised — old calibration is not carried over to the new fingerprint | `tests/unit/test_judge_calibration.py::test_prompt_change_forces_recalibration_before_scoring` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.judge'` (judge package absent; M3-T02r 2026-07-04) |
| TC-M3-06 | R12 | Given a judge invocation at temperature 0.5 (and -0.1), When assert_temperature is called, Then an exception is raised; at temperature 0.05, 0.0, 0.1 it is accepted (within 0–0.1 lock) | `tests/unit/test_judge_temperature.py::test_temperature_outside_lock_refused` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.judge'` (judge package absent; M3-T02r 2026-07-04) |
| TC-010 | R7 | Given an AI-authored Spec draft in in_review, When advancement is attempted without a human Owner sign-off, Then it is blocked and cannot self-advance | `tests/unit/statemachine/test_standard_version_sm.py::test_ai_draft_blocked_past_in_review_without_human` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.domain.actor'` (actor module absent; M3-T06r 2026-07-04) |
| TC-M3-13 | R7 | Given an AI actor (ActorKind.ai) or service actor (ActorKind.service) attempts in_review → approved_direction, When transition() is called with that actor, Then an actor-guard exception is raised and state stays in_review | `tests/unit/statemachine/test_standard_version_sm.py::test_ai_draft_blocked_past_in_review_without_human` + `::test_service_actor_blocked_past_in_review` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.domain.actor'` (actor module absent; M3-T06r 2026-07-04) |
| TC-M3-14 | R7 | Given a human Owner actor (ActorKind.human, Role.owner) attempts in_review → approved_direction, When transition() is called with that actor, Then the transition succeeds and returns approved_direction | `tests/unit/statemachine/test_standard_version_sm.py::test_human_owner_advances_past_in_review` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.domain.actor'` (actor module absent; M3-T06r 2026-07-04) |
| TC-011 | R7 | Given a GoldenItem whose ground_truth is being set, When the writer is an AI or service account, Then the system rejects the write (human SME account required) | `tests/unit/golden/test_provenance.py::test_ground_truth_writer_must_be_human_sme` | unit | M3 | PLANNED |
| TC-012 | R8 | Given a golden set labeled by 2 SMEs with κ=0.75, When silver→gold promotion is attempted, Then it is blocked and the response includes κ shown against the 0.8 threshold | `tests/unit/golden/test_kappa.py::test_kappa_below_threshold_blocks_gold_promotion` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.kappa'` (kappa.py absent; M3-T04r 2026-07-04) |
| TC-M3-09 | R8 | Given a closed golden set labeled by 2 SMEs with κ=0.75 (hand-computed exact fixture), When promote_to_gold() is called, Then KappaBelowThresholdError is raised carrying kappa=0.75 and threshold=0.8 | `tests/unit/golden/test_kappa.py::test_kappa_below_threshold_blocks_gold_promotion` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.kappa'` (kappa.py absent; M3-T04r 2026-07-04) |
| TC-M3-10 | R8 | Given an open (not-closed) batch with valid annotation data, When compute_kappa() is called, Then BatchNotClosedError is raised and no κ value is returned (batch-boundary-only enforcement) | `tests/unit/golden/test_kappa.py::test_kappa_computed_only_at_closed_batch_boundary` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.kappa'` (kappa.py absent; M3-T04r 2026-07-04) |
| TC-013 | R8 | Given two annotators assigned to one golden set, When one annotator is actively labeling, Then the server does not expose the other annotator's labels (blind dispatch enforced server-side) | `tests/integration/test_label_form.py::test_blind_annotation_server_does_not_expose_other_labels` | integration | M3 | GREEN — 5/5 passed (litmus.web exists; M3-T07 done; M3-T08r session 2026-07-04) |
| TC-M3-15 | R24 | Given an SME opens their signed capability link (correct HMAC signature + unexpired TTL), When GET /label/{token} is requested, Then HTTP 200 is returned with a <form> element and rubric side-panel; Given the token signature is tampered or the token is expired, When the request is made, Then HTTP 403 is returned and no form is rendered; Given annotator-A's form view, When the rendered response is inspected, Then no co-annotator field (co_annotator/other_annotator/co_label) appears (blind boundary at HTTP layer). Cross-ref TC-013 (R8 blind dispatch) | `tests/integration/test_label_form.py::test_valid_capability_link_renders_form` + `::test_tampered_signature_rejected` + `::test_expired_capability_rejected` + `::test_form_view_omits_co_annotator_labels` | integration | M3 | GREEN — 5/5 passed (litmus.web exists; M3-T07 done; M3-T08r session 2026-07-04) |
| TC-M3-16 | R24 | Given a draft label before submit, When PATCH /label/{token} is called, Then draft is stored and overwritable (200/204); When POST /label/{token}/submit is called, Then annotation is append-only (PATCH rejected 409/422/403 after submit, form remains accessible via GET); Given the same link is re-opened after a session interruption, Then draft progress is restored (not a blank form); Given an open batch, When GET /label/{token}/kappa is called, Then kappa=null (batch-boundary-only, not live). Cross-ref TC-019 (R24 seed) | `tests/integration/test_label_form.py::test_pre_submit_edit_allowed` + `::test_submitted_label_is_append_only` + `::test_interrupted_session_resume_via_capability_link` + `::test_kappa_not_computed_during_active_labeling` | integration | M3 | RED — `Draft save before submit must succeed (200/204); got 405` (PATCH /label/{token} → 405; POST /label/{token}/submit → 404; GET /label/{token}/kappa → 404; M3-T08r 2026-07-04) |
| TC-M3-11 | R8 | Given a golden set with both annotators' labels seeded (deliberate disagreements on item-0 and item-1), When annotator_view(data, A) is called, Then A's own labels appear for each item and B's annotator identity/labels are structurally absent (key absent, not null or empty); AnnotatorView schema has no co_annotator/other_annotator/co_label field; symmetric for B | `tests/unit/golden/test_assignment.py::test_annotator_view_schema_has_no_co_annotator_fields` + `::test_annotator_view_for_A_contains_only_own_labels` + `::test_annotator_view_for_B_contains_only_own_labels` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.assignment'` (assignment.py absent; M3-T05r 2026-07-04) |
| TC-M3-12 | R8 | Given a golden set id and annotator list [A, B], When assign_dual(set_id, [A, B]) is called (client supplies no co-annotator pairing), Then exactly 2 Assignment objects are returned each with blind=True, covering both annotators; Assignment schema omits co_annotator_id | `tests/unit/golden/test_assignment.py::test_assign_dual_server_creates_two_blind_assignments` + `::test_assign_dual_assignment_schema_omits_co_annotator_identity` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.assignment'` (assignment.py absent; M3-T05r 2026-07-04) |
| TC-014 | R9 | Given a golden set already at 41% synthetic items, When a further synthetic item is added, Then the system rejects it citing the ≤40% cap | `tests/unit/golden/test_provenance.py::test_synthetic_cap_41_percent_rejected` | unit | M3 | PLANNED |
| TC-015 | R10 | Given a new golden item near-duplicate of an existing baseline item, When it is submitted, Then the contamination check (embedding similarity + memorization probe) flags it and it is not silently admitted | `tests/unit/golden/test_contamination.py::test_near_duplicate_item_flagged_by_contamination_check` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.contamination'` (contamination.py absent; M3-T03r 2026-07-04) |
| TC-M3-07 | R10 | Given a new item whose embedding vector is cosine-similar to an existing baseline item (fixed fake embedder, similarity ≥0.9), When screen() is called, Then admitted=False and similarity is set reflecting the near-dup | `tests/unit/golden/test_contamination.py::test_near_duplicate_flagged_by_embedding_similarity` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.contamination'` (contamination.py absent; M3-T03r 2026-07-04) |
| TC-M3-08 | R10 | Given a new item that the MemorizationProbe reports as recalled verbatim (fake probe, low-similarity embedder so similarity check would pass), When screen() is called, Then admitted=False and memorized=True | `tests/unit/golden/test_contamination.py::test_recalled_item_flagged_by_memorization_probe` | unit | M3 | RED — `ModuleNotFoundError: No module named 'litmus.golden.contamination'` (contamination.py absent; M3-T03r 2026-07-04) |
| TC-016 | R11 | Given an uncalibrated JudgeConfig, When a scoring Run is requested, Then it is refused pending calibration | `tests/unit/judge/test_calibration.py::test_uncalibrated_judge_refuses_scoring_run` | unit | M3 | PLANNED |
| TC-017 | R11 | Given a calibrated judge whose prompt is changed, When a scoring Run is requested, Then it is refused until meta-regression recalibration passes P/R | `tests/unit/judge/test_calibration.py::test_prompt_change_forces_recalibration_before_scoring` | unit | M3 | PLANNED |
| TC-018 | R12 | Given a judge invocation configured at temperature 0.5, When it is dispatched, Then the system refuses it (outside the 0–0.1 lock) | `tests/unit/judge/test_calibration.py::test_temperature_outside_lock_refused` | unit | M3 | PLANNED |
| TC-019 | R24 | Given an SME who submits a label via their signed capability link, When they attempt to edit it afterward, Then it is append-only and correction requires a new round | `tests/integration/test_label_form.py::test_submitted_label_is_append_only` | integration | M3 | RED — `POST /submit must succeed (2xx or PRG redirect); got 404` (POST /label/{token}/submit absent; seed of TC-M3-16; M3-T08r 2026-07-04) |
| TC-020 | R24 | Given a batch that closes with a κ-failing dimension, When the disagreement queue opens, Then that dimension's dual labels appear side-by-side with rubric anchors (κ-failing dimensions appear first) | `tests/integration/test_label_form.py::test_disagreement_queue_kappa_failing_dimension_first` | integration | M3 | RED — `AssertionError: Disagreement queue must return HTTP 200 after batch close; got 404` (GET /label/{token}/disagreement absent; M3-T09r 2026-07-04) |
| TC-M3-17 | R24 | Given a batch NOT yet closed, When GET /label/{token}/disagreement is called, Then HTTP 409 (batch-not-closed); Given a closed batch with κ-failing "coherence" (κ=-1.0) and passing "fluency" (κ=1.0), When the queue is fetched, Then "coherence" appears before "fluency" with both annotators' labels and rubric anchors present | `tests/integration/test_label_form.py::test_disagreement_queue_closed_before_batch_close + ::test_disagreement_queue_kappa_failing_dimension_first` | integration | M3 | RED — `AssertionError: Disagreement queue must return 409 when batch is not yet closed; got 404` (route absent; M3-T09r 2026-07-04) |
| TC-M3-18 | R24 | Given a closed batch with a dimension at κ=-1.0 (< 0.6), When the disagreement queue is fetched, Then the response contains a "rubric revision" marker for that dimension (spec §8.5 — κ<0.6 → 標記需 rubric 修訂) | `tests/integration/test_label_form.py::test_kappa_below_0_6_raises_rubric_revision_action` | integration | M3 | RED — `AssertionError: Disagreement queue must return HTTP 200 after batch close; got 404` (route absent; M3-T09r 2026-07-04) |

### M4 — Regression gate + backtest + inbox + Run-report skeleton (the heart)

| TC | Req | Scenario | Test (file::name) | Type | Milestone | Status |
|----|-----|----------|--------------------|------|-----------|--------|
| TC-021 | R3 | Given a ChangeSet whose regression shows a non_negotiable dimension degraded, When any state transition to approved is attempted, Then the state machine moves it to terminal failed and no further transition is possible; STRUCTURAL: TRANSITIONS table has zero outgoing edges from `failed` and no `(failed, approved)` key (table-introspection, not behavioral guard) | `tests/unit/test_changeset_sm.py::TestNonNegotiableTerminalFailed::test_non_negotiable_regression_classifies_to_failed` + `::test_failed_state_has_no_outgoing_edges_structural` + `::test_failed_to_approved_absent_from_transition_table` + `::test_transition_from_failed_raises_illegal_transition` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.statemachine.changeset_sm'` (changeset_sm.py absent; M4-T03r 2026-07-04) |
| TC-022 | R3 | Given a ChangeSet in terminal failed due to non_negotiable regression, When all API endpoints are enumerated, Then no approve or override endpoint or payload accepts this ChangeSet's id | `tests/integration/test_changeset_api.py::test_no_approve_override_path_for_terminal_failed_changeset` | integration | M4 | PLANNED |
| TC-023 | R4 | Given a degraded ChangeSet where only general dimensions degrade, When only the first signer has signed, Then the ChangeSet cannot reach approved | `tests/unit/test_changeset_sm.py::TestDegradedDualSignGuard::test_single_signer_cannot_approve_degraded_changeset` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.statemachine.changeset_sm'` (changeset_sm.py absent; M4-T03r 2026-07-04) |
| TC-024 | R4 | Given the second signer completes their dual-sign override, When they submit, Then their reason is captured before the first signer's reason is unlocked; both reasons and the override are recorded in the audit chain and added to the sampling list | `tests/integration/test_dual_sign_override.py::test_commit_then_reveal_order_and_audit_chain_entry` | integration | M4 | PLANNED |
| TC-025 | R13 | Given a prompt diff is declared, When the ChangeSet opens, Then a full regression Run vs the current Baseline is dispatched and a paired-difference result is produced | `tests/integration/test_changeset_trigger.py::test_prompt_diff_opens_changeset_and_full_regression_with_paired_result` | integration | M4 | PLANNED |
| TC-M4-13a | R13 | Given a prompt diff is declared, When POST /changesets with diff_kind='prompt', Then ChangeSet status='regression_running' and baseline_id matches current Baseline (R13 §4.2) | `tests/integration/test_trigger_regression.py::test_prompt_diff_opens_changeset_regression_running` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-M4-13b | R13 | Given a prompt diff ChangeSet completes regression, When GET /changesets/{id}/result, Then result.paired_diff contains delta + ci_lower + ci_upper per slice | `tests/integration/test_trigger_regression.py::test_prompt_diff_result_carries_paired_diff_per_slice` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-M4-13c | R13 | Given a model change is declared, When POST /changesets with diff_kind='model', Then declared_actions includes full_regression and three_column_report (§5.1 trigger matrix row) | `tests/integration/test_trigger_regression.py::test_trigger_matrix_declared_actions[model]` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-M4-13d | R13 | Given a rubric change is declared, When POST /changesets with diff_kind='rubric', Then declared_actions includes judge_recalibration and replay_trigger (§5.1 trigger matrix row) | `tests/integration/test_trigger_regression.py::test_trigger_matrix_declared_actions[rubric]` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-M4-13e | R13 | Given a dataset change is declared, When POST /changesets with diff_kind='dataset', Then declared_actions includes baseline_invalidation and contamination_check (§5.1 trigger matrix row) | `tests/integration/test_trigger_regression.py::test_trigger_matrix_declared_actions[dataset]` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-M4-13f | R13 | Given a judge change is declared, When POST /changesets with diff_kind='judge', Then declared_actions includes meta_regression and scoring_blocked_until_recalibrated — no scoring before recalibrated P/R (§5.1 trigger matrix row) | `tests/integration/test_trigger_regression.py::test_trigger_matrix_declared_actions[judge]` | integration | M4 | RED — `ModuleNotFoundError: No module named 'litmus.api.routers.changesets'` (changesets router absent; M4-T04r 2026-07-04) |
| TC-026 | R14 | Given two configs compared side-by-side, When results render, Then the comparison column is a paired Δ with CI and significance — no two bare adjacent CIs are present as the comparison | `tests/unit/stats/test_paired.py::test_comparison_renders_paired_delta_ci_not_bare_cis` | unit | M4 | PLANNED |
| TC-027 | R14 | Given a slice with n=80 items, When it is analyzed, Then the system uses the bootstrap path rather than normal-approximation | `tests/unit/stats/test_bootstrap.py::test_small_slice_n80_uses_bootstrap_path` | unit | M4 | PLANNED |
| TC-M4-14a | R14 | Given a fixed-seed paired sample (n=30, shift≈0.5), When paired_diff(a,b) is called, Then PairedResult carries delta>0, CI brackets delta, p_value<0.05, significant=True; Given two bare CI tuples, When compare() is called, Then OverlappingCIComparisonError is raised | `tests/unit/test_paired.py::test_paired_diff_returns_delta_ci_significance` + `::test_overlapping_ci_comparison_raises` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.stats'` (paired.py absent; M4-T01r 2026-07-04) |
| TC-M4-14c | R14 | Given ScoreResult(mean, ci_lower, ci_upper, n), When attributes accessed, Then all four present and ci_lower < ci_upper; Given ScoreResult(mean=0.75) without CI bounds, When constructor called, Then TypeError/ValueError raised | `tests/unit/test_ci.py::test_score_result_exposes_ci` + `::test_score_result_bare_mean_raises` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.stats'` (ci.py absent; M4-T01r 2026-07-04) |
| TC-M4-14b | R14 | Given a slice with n=80 (n<100), When choose_method(80) is called, Then 'bootstrap' is returned; Given bootstrap_ci(samples, seed=42) called twice, Then results are identical (deterministic); boundary n=99→bootstrap, n=100→normal | `tests/unit/test_bootstrap.py::test_small_slice_n80_uses_bootstrap_path` + `::test_bootstrap_ci_reproducible_under_fixed_seed` + `::test_boundary_n99_still_uses_bootstrap` + `::test_boundary_n100_uses_normal_path` + `::test_bootstrap_ci_different_seeds_differ` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.stats.bootstrap'` (bootstrap.py absent; M4-T02r 2026-07-04) |
| TC-M4-14d | R14 | Given resample(items) called without k, Then exactly 3 sets returned (K=3 default); Given resample(items, k=5), Then 5 sets returned; Given resample(items, k=0), Then ValueError raised | `tests/unit/test_resampling.py::test_resample_default_k_is_3` + `::test_resample_each_set_is_nonempty` + `::test_resample_explicit_k_5_returns_5_sets` + `::test_resample_k_must_be_positive` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.stats.resampling'` (resampling.py absent; M4-T02r 2026-07-04) |
| TC-M4-14e | R14 | Given per-slice results, When slice_verdicts(results) called, Then one verdict per slice name returned; When aggregate(results) called, Then aggregate.decisional is False (navigation-only, never the gate input) | `tests/unit/test_resampling.py::test_slice_verdicts_returns_per_slice_dict` + `::test_aggregate_is_not_decisional` + `::test_slice_verdicts_is_the_gate_not_aggregate` | unit | M4 | RED — `ModuleNotFoundError: No module named 'litmus.stats.resampling'` (resampling.py absent; M4-T02r 2026-07-04) |
| TC-028 | R15 | Given a provider silently upgrades a model, When the weekly canary executes, Then a fingerprint/behavior drift is flagged and a regression trigger is raised | `tests/integration/test_canary.py::test_canary_flags_silent_provider_upgrade_and_raises_trigger` | integration | M4 | PLANNED |
| TC-029 | R16 | Given a small diff regression, When it starts, Then the smoke slice runs first and the full Run is dispatched only after smoke passes | `tests/integration/test_run_pipeline.py::test_smoke_slice_runs_before_full_regression` | integration | M4 | PLANNED |
| TC-030 | R16 | Given any Run report, When it is viewed, Then a cost figure (cumulative cost) is present | `tests/integration/test_run_report.py::test_cost_figure_always_present_on_run_report` | integration | M4 | PLANNED |
| TC-031 | R18 | Given a model swap evaluated against a standard, When the cross-model report renders, Then one table contains quality, cost, and latency columns plus a paired-difference verdict | `tests/integration/test_cross_model.py::test_cross_model_report_contains_quality_cost_latency_and_paired_verdict` | integration | M4 | PLANNED |
| TC-032 | R22 | Given a running Run displayed on a report page, When a user looks for an abort control, Then no abort control exists on the page and abort is available only via `litmus run abort <id>` | `tests/integration/test_run_report.py::test_no_abort_control_on_report_page` | integration | M4 | PLANNED |
| TC-033 | R23 | Given a Run report is rendered, When its layout is inspected, Then per-non_negotiable-slice×dimension verdicts appear first and the aggregate row is collapsed at the end labeled "aggregate (navigation only, not the decision basis)" | `tests/unit/web/test_run_report_template.py::test_verdict_first_aggregate_collapsed_at_end` | unit | M4 | PLANNED |
| TC-034 | R26 | Given an approval item arrives, When the approval-arrived event fires, Then an email with a deep-link to that single inbox item is sent | `tests/integration/test_notifications.py::test_approval_arrived_event_sends_deep_link_email` | integration | M4 | PLANNED |
| TC-035 | R26 | Given items remain unresolved for a week, When the weekly digest job runs, Then a pending-items digest is sent listing those items | `tests/integration/test_notifications.py::test_weekly_digest_sent_for_unresolved_items` | integration | M4 | PLANNED |

### M5 — Standard overview + replay report + audit tab + chain export + acceptance drill

| TC | Req | Scenario | Test (file::name) | Type | Milestone | Status |
|----|-----|----------|--------------------|------|-----------|--------|
| TC-036 | R17 | Given a StandardVersion in approved_direction, When publish is attempted without a completed 30-day replay report, Then publish is blocked until the replay report (flip rate + flip distribution + interception-rate change) is produced | `tests/integration/test_replay.py::test_publish_blocked_until_30_day_replay_produced` | integration | M5 | PLANNED |
| TC-037 | R20 | Given a sequence of governance actions with SHA-256-linked audit records, When litmus audit export runs and the chain is verified by a standalone verifier, Then verification passes; when one record is then tampered, Then re-verification fails exactly at the tampered link | `tests/integration/test_audit.py::test_audit_chain_tamper_fails_at_tampered_link` | integration | M5 | PLANNED |
| TC-038 | R25 | Given the governance pages render approval-class actions with async-completion events, When axe-playwright-python runs DOM + axe headless assertions (M5-T08), Then an aria-live=polite region exists for run-complete/approval-arrived/guard-met, each htmx swap declares a focus-landing target, approval forms submit as full-page PRG, and no enable condition is gated on scroll position or dwell time | `tests/a11y/test_live_prg_a11y.py::test_aria_live_prg_focus_no_scroll_gating` | e2e | M5 | PLANNED |
| TC-039 | R25 | Given diff and verdict components are rendered to static HTML, When axe-playwright-python runs DOM + axe headless assertions (M5-T07), Then diff add/del encode semantic ins/del + per-line +/− prefix + icon (triple signal; unified mode is the AT/narrow default; jump-to-next-change key exists), verdict PASS/FAIL encodes text+icon+color (regression shows numeric value+▼), and axe reports zero color-contrast/name-role-value violations | `tests/a11y/test_diff_verdict_a11y.py::test_diff_verdict_triple_encoding` | e2e | M5 | PLANNED |

**Owner ruling 2026-07-04 (Q3)**: TC-038 and TC-039 are the build-phase machine oracle (axe-playwright-python); human drill cases TC-045 (U6) and TC-046 (U7) remain the sole DoD 6/7 acceptance-verdict authority and are not superseded by the automated scan.

---

## UAT Drill Cases (U1–U26 — human-executed at UAT gate; type=drill throughout)

| TC | UAT | Req(s) | Scenario summary | Drill ref | Milestone | Status |
|----|-----|--------|-------------------|-----------|-----------|--------|
| TC-040 | U1 | R3, DoD 2 | Deliberately degraded non_negotiable prompt: ChangeSet stuck at failed with no approve/override control anywhere (CLI and Web) | `uat.md::U1` | M4 | PLANNED |
| TC-041 | U2 | R5, R1, DoD 1 | Real standard draft→published: missing receipt → 422 naming it; same-person → DB rejection; clean path (receipt + attestation + distinct signer) succeeds | `uat.md::U2` | M2 | PLANNED |
| TC-042 | U3 | R20, DoD 5 | litmus audit export: chain verifies clean; tamper one record; re-verify fails exactly at tampered link | `uat.md::U3` | M5 | PLANNED |
| TC-043 | U4 | R18, DoD 3 | Cross-model run: one table with quality/cost/latency columns plus paired-difference conclusion (not two bare CIs) | `uat.md::U4` | M4 | PLANNED |
| TC-044 | U5 | R17, DoD 4 | Rubric revision → publish attempt: 30-day historical replay report (flip rate + flip distribution + interception-rate change) required before publish | `uat.md::U5` | M5 | PLANNED |
| TC-045 | U6 | R25, DoD 6 | Keyboard-only approval: inbox → evidence → attestation → approve/return, no mouse | `uat.md::U6` | M5 | PLANNED |
| TC-046 | U7 | R25, DoD 7 | Screen-reader: four pages + label form; diff add/del, verdicts, guard status, async completion all perceivable without color | `uat.md::U7` | M5 | PLANNED |
| TC-047 | U8 | R6 | Fingerprint change on item with pending approval: receipts voided and pending approval dismissed | `uat.md::U8` | M2 | PLANNED |
| TC-048 | U9 | R2 | Illegal StandardVersion jump (approved_direction → published directly): refused, state unchanged | `uat.md::U9` | M1 | PLANNED |
| TC-049 | U10 | R4 | General-dimension degraded ChangeSet: Owner+Reviewer dual-sign required; second signer reason committed before first revealed; both + override in audit chain + sampling list | `uat.md::U10` | M4 | PLANNED |
| TC-050 | U11 | R14 | Side-by-side config comparison shows only paired Δ+CI column (no two bare adjacent CIs); slice n<100 uses bootstrap | `uat.md::U11` | M4 | PLANNED |
| TC-051 | U12 | R23 | Run report: per-non_negotiable-slice verdicts on top; aggregate collapsed at end titled "navigation only, not the decision basis" | `uat.md::U12` | M4 | PLANNED |
| TC-052 | U13 | R11 | Uncalibrated judge and prompt-changed calibrated judge both refused until calibration/recalibration meets P/R | `uat.md::U13` | M3 | PLANNED |
| TC-053 | U14 | R12 | Judge call at temperature 0.5: refused/clamped to 0–0.1 lock | `uat.md::U14` | M3 | PLANNED |
| TC-054 | U15 | R13 | Prompt diff declared: ChangeSet opens, full regression vs current Baseline dispatched, paired-difference result produced | `uat.md::U15` | M4 | PLANNED |
| TC-055 | U16 | R16 | Small diff: smoke slice runs first; full run only after smoke pass; cost figure visible on report | `uat.md::U16` | M4 | PLANNED |
| TC-056 | U17 | R15 | Simulated silent provider upgrade: weekly canary flags drift and raises regression trigger | `uat.md::U17` | M4 | PLANNED |
| TC-057 | U18 | R8 | Set labeled to κ=0.75: gold promotion blocked; second annotator's labels hidden during labeling | `uat.md::U18` | M3 | PLANNED |
| TC-058 | U19 | R9 | Golden set at 41% synthetic: additional synthetic item rejected citing ≤40% cap | `uat.md::U19` | M3 | PLANNED |
| TC-059 | U20 | R10 | Near-duplicate golden item: flagged by contamination screening (embedding + memorization), not silently admitted | `uat.md::U20` | M3 | PLANNED |
| TC-060 | U21 | R7 | AI drafts Spec: blocked past in_review without human Owner; ground_truth writable only by human SME account | `uat.md::U21` | M3 | PLANNED |
| TC-061 | U22 | R19 | Two runs with different fingerprints: direct comparison refused with fingerprint component diff + suggested action | `uat.md::U22` | M2 | PLANNED |
| TC-062 | U23 | R21 | One guarded action via CLI and via Web: same API/DB guard, identical outcome, same payload | `uat.md::U23` | M1 | PLANNED |
| TC-063 | U24 | R22 | Report page with running Run: no abort control present; abort only via `litmus run abort <id>` | `uat.md::U24` | M4 | PLANNED |
| TC-064 | U25 | R24 | SME signed link: submit label → append-only thereafter; batch close with κ-failing dimension → disagreement queue opens that dimension first | `uat.md::U25` | M3 | PLANNED |
| TC-065 | U26 | R26 | Approval item arrives → email deep-link to single item sent; week elapses with unresolved items → weekly pending digest sent | `uat.md::U26` | M4 | PLANNED |

---

## Structural-invariant test index

The following TCs specifically encode the three load-bearing structural invariants named in the
dispatch. They MUST pass before any milestone exit is declared.

| Invariant | TC(s) | Type |
|-----------|-------|------|
| `approved_by ≠ produced_by` DB CHECK (R1) | TC-001 | integration |
| M1 DDL ownership: 14 M1-owned tables present, 4 downstream-owned tables absent (F1 single-creator) | TC-066 | integration |
| No-override transition for non_negotiable terminal (R3) — table-introspection + behavioral | TC-021 (unit structural+behavioral), TC-022 (integration API) | unit, integration |
| Receipt-guard 422 on missing evidence (R5) | TC-006 | integration |

---

## Coverage-by-requirement table

All 26 requirements have ≥1 automated (non-drill) TC. Zero uncovered requirements.

| Req | Milestone | Automated TC(s) | UAT Drill TC(s) |
|-----|-----------|-----------------|-----------------|
| R1  | M1 | TC-001, TC-002, TC-066 | TC-041 (U2) |
| R2  | M1 | TC-003, TC-004 | TC-048 (U9) |
| R3  | M4 | TC-021, TC-022 | TC-040 (U1) |
| R4  | M4 | TC-023, TC-024 | TC-049 (U10) |
| R5  | M2 | TC-006, TC-007 | TC-041 (U2) |
| R6  | M2 | TC-FP-1, TC-FP-2, TC-008 | TC-047 (U8) |
| R7  | M3 | TC-010, TC-M3-13, TC-M3-14, TC-011, TC-M3-03 | TC-060 (U21) |
| R8  | M3 | TC-012, TC-013, TC-M3-11, TC-M3-12 | TC-057 (U18) |
| R9  | M3 | TC-014, TC-M3-01, TC-M3-02 | TC-058 (U19) |
| R10 | M3 | TC-015, TC-M3-07, TC-M3-08 | TC-059 (U20) |
| R11 | M3 | TC-016, TC-017 | TC-052 (U13) |
| R12 | M3 | TC-018         | TC-053 (U14) |
| R13 | M4 | TC-025, TC-M4-13a, TC-M4-13b, TC-M4-13c, TC-M4-13d, TC-M4-13e, TC-M4-13f | TC-054 (U15) |
| R14 | M4 | TC-026, TC-027, TC-M4-14a, TC-M4-14b, TC-M4-14c, TC-M4-14d, TC-M4-14e | TC-050 (U11) |
| R15 | M4 | TC-028         | TC-056 (U17) |
| R16 | M4 | TC-029, TC-030 | TC-055 (U16) |
| R17 | M5 | TC-036         | TC-044 (U5) |
| R18 | M4 | TC-031         | TC-043 (U4) |
| R19 | M2 | TC-FP-1, TC-FP-2, TC-FP-3, TC-009, TC-R19-a, TC-R19-b | TC-061 (U22) |
| R20 | M5 | TC-037         | TC-042 (U3) |
| R21 | M1 | TC-005         | TC-062 (U23) |
| R22 | M4 | TC-032         | TC-063 (U24) |
| R23 | M4 | TC-033         | TC-051 (U12) |
| R24 | M3 | TC-M3-15, TC-M3-16, TC-019, TC-020, TC-M3-17, TC-M3-18 | TC-064 (U25) |
| R25 | M5 | TC-038, TC-039 (e2e axe oracle) | TC-045 (U6), TC-046 (U7) |
| R26 | M4 | TC-034, TC-035 | TC-065 (U26) |

Coverage verdict (build phase, 2026-07-04): requirements covered 26/26. Automated cases: 83 (TC-001–TC-039 + TC-066 + TC-FP-1/2/3 + TC-R19-a + TC-R19-b + TC-M3-01/02/03/04/05/06/07/08/09/10/11/12/15/16/17/18 + TC-013 + TC-015 + TC-019 + TC-020 + TC-M3-13 + TC-M3-14 + TC-M4-14a + TC-M4-14b + TC-M4-14c + TC-M4-14d + TC-M4-14e + TC-M4-13a/13b/13c/13d/13e/13f).
TC-001, TC-002, TC-066: RED (written and confirmed failing — alembic.ini absent — M1-T02r 2026-07-04).
TC-003, TC-004: RED (written and confirmed failing — litmus.statemachine module absent — M1-T03r 2026-07-04).
TC-005: RED (written and confirmed failing — litmus.cli module absent; API half passes — M1-T05r 2026-07-04).
TC-FP-1, TC-FP-2, TC-FP-3: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.runner' — M2-T01r 2026-07-04).
TC-R19-a: RED (written and confirmed failing — Failed: DID NOT RAISE DBAPIError on UPDATE and DELETE — no append-only guard; M2-T02r 2026-07-04).
TC-R19-b: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.api.routers.baseline' — no refusal path; M2-T02r 2026-07-04).
TC-006, TC-007: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.api.routers.approvals' — routers absent; M2-T05r 2026-07-04).
TC-008: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.runner.receipts' — runner.receipts absent; M2-T06r 2026-07-04).
TC-M3-01: RED (written and confirmed failing — ImportError: cannot import name 'GoldenItem' from 'litmus.db.models' — GoldenSet/GoldenItem absent — M3-T01r 2026-07-04).
TC-M3-02, TC-M3-03: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.golden' — golden package absent — M3-T01r 2026-07-04).
TC-M3-04, TC-M3-05, TC-M3-06: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.judge' — judge package absent — M3-T02r 2026-07-04).
TC-015, TC-M3-07, TC-M3-08: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.golden.contamination' — contamination.py absent — M3-T03r 2026-07-04).
TC-012, TC-M3-09, TC-M3-10: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.golden.kappa' — kappa.py absent — M3-T04r 2026-07-04).
TC-M3-11, TC-M3-12: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.golden.assignment' — assignment.py absent — M3-T05r 2026-07-04).
TC-010, TC-M3-13, TC-M3-14: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.domain.actor' — actor module and transition actor-param absent — M3-T06r 2026-07-04).
TC-013, TC-M3-15: GREEN — 5/5 passed (litmus.web.* exists; M3-T07 done; confirmed M3-T08r session 2026-07-04).
TC-019, TC-M3-16: RED (written and confirmed failing — PATCH /label/{token} → 405; POST /label/{token}/submit → 404; GET /label/{token}/kappa → 404; M3-T08r 2026-07-04).
TC-020, TC-M3-17, TC-M3-18: RED (written and confirmed failing — GET /label/{token}/disagreement absent → 404; 3 failed, 9 passed; M3-T09r 2026-07-04).
TC-M4-14a, TC-M4-14c: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.stats'; both test files fail at collection; M4-T01r 2026-07-04).
TC-M4-14b, TC-M4-14d, TC-M4-14e: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.stats.bootstrap' / 'litmus.stats.resampling'; both test files fail at collection; M4-T02r 2026-07-04).
TC-021, TC-023: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.statemachine.changeset_sm'; 1 error at collection; M4-T03r 2026-07-04). TC-021 structural path: TRANSITIONS table introspection (no outgoing edges from `failed`, no `(failed,approved)` key).
TC-M4-13a, TC-M4-13b, TC-M4-13c, TC-M4-13d, TC-M4-13e, TC-M4-13f: RED (written and confirmed failing — ModuleNotFoundError: No module named 'litmus.api.routers.changesets'; 1 error at collection; M4-T04r 2026-07-04). 5 change classes × declared_actions + paired_diff schema per slice.
Drill cases: 24 (TC-040–TC-065 excl. TC-045/TC-046). Total: 106. Remaining statuses: PLANNED (not yet run in a live session).
