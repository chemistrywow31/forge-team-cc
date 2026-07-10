# Amendments — litmus-impl-plan (verify phase)

Append-only during build/verify. Each block carries RFC 2119 language and evidence lines
(commit hash + file:line). Authored by spec-analyst at the verify gate, 2026-07-05.
These are model-judged sign-offs; the binding oracle remains the external test suite (EC-3).

---

## AMENDED 2026-07-05 — A1: Scope ruling on code-review finding 3 (publish/replay/baseline wiring)

**Verdict: IN-SCOPE for M1–M5 verify-phase completion. Not a new feature — adapter wiring of
already-tested domain logic to the CLI/API surfaces the spec-delta oracles require.**

The spec-delta makes R17/R19/R20 MUST requirements whose scenarios and UAT drills (U5, U22, U3,
DoD 1/4/5) are *end-to-end* observable oracles. The domain cores that satisfy them already exist
and are green:
- `run_replay` / `ReplayReport` — proven by `litmus/tests/integration/test_replay.py`
  (TestReplayReportFields, deterministic 10-sample fixture).
- `_require_replay_report` publish guard — wired in `standard_version_sm.py:74-95`, table entry
  `standard_version_sm.py:116` `(baselined→published): [_require_replay_report]`.
- `compare_fingerprints` cross-fingerprint refusal — `api/routers/baseline.py:34-80`.
- `build_export_bundle` audit chain — reachable from `cli/main.py:38-55`.

What is stubbed is the thin adapter layer only:
- `cli/main.py:226-227` `replay` → `_stub("replay")` (exits 1); `baseline show/verify` call the
  stub routes below; `std publish` / `change` verbs are `_stub`.
- `api/routers/replay.py:24-39` `POST /replay` returns `{"status":"accepted"}` — never calls
  `run_replay`, never persists a report.
- `api/routers/baseline.py:90-114` `show_baseline`/`verify_baseline` return placeholder payloads;
  never invoke `compare_fingerprints` against real ledger rows.
- `cli/main.py:53-54` audit export emits `build_export_bundle([])` — no DB-backed range query.

Consequence if left as stubs: R17 (§R17 scenario "publish attempted without the replay report →
blocked until the 30-day replay is produced"), R19 (§R19 scenario), R20 (§R20 tamper-detection),
and UAT U5/U22/U3 + DoD 1/4/5 human drills are **not end-to-end triggerable** — the requirements
would pass unit oracles but fail their spec-mandated observable scenarios and the UAT gate.

**Ruling (RFC 2119):** the build team MUST complete this wiring within the verify phase before the
UAT gate: (a) `POST /replay` and `litmus replay --window 30d` MUST invoke `run_replay` and persist
the report; (b) the `baselined→published` publish path (CLI `std publish` + its API route) MUST be
reachable so the persisted `replay_report_id` gates it; (c) `baseline show/verify` MUST call
`compare_fingerprints` against ledger rows; (d) `audit export --range` MUST perform the DB range
query. No new requirement is ADDED; no scenario changes. Any behavior beyond wiring the existing
cores (new endpoints, new stats) is OUT of this ruling and needs its own amendment.

Impact on plan tasks: no M1–M5 build task is invalidated; these are net-new verify-phase closure
tasks (suggest M5-T11..T14) plus finding-1/finding-2 fixes (A4, and the hash-formula MED).

Evidence: findings.md verify verdict (acc93073) items 3 + mechanical notes; stub lines cited above.

---

## AMENDED 2026-07-05 — A2: Sign-off, D-B4 revision-pinned ownership assertion (commit 39284a3)

**Verdict: APPROVED — oracle strength PRESERVED and made revision-correct (net stronger).**

Change: `test_db_constraints.py` introspects the DDL ownership map against a side-database upgraded
to exactly revision `0001` (`m1_baseline_engine`, lines 94-136) instead of `head`.

Oracle-strength analysis: the assertions themselves are byte-for-byte unchanged — `M1_OWNED_TABLES`
present (line 203-204) AND `DOWNSTREAM_OWNED_TABLES` absent (line 206-210). Only the DB revision the
check runs against narrowed from `head` to `0001`. This is the correct boundary: "M1 baseline
creates none of golden_set/golden_item/judge_calibration/event" is a property of revision 0001, not
of head. At head (post-M3) those tables MUST exist (their designated creators are downstream
migrations), so asserting their absence at head was a time-bomb — it tripped the moment M3's
migration landed (B-15). Pinning to 0001 tests F1 single-creator at the revision that owns it. The
same-person CHECK oracle (`test_same_person_approval_db_rejected`, lines 143-176) still runs against
`head` (`db_engine`) — unchanged. No assertion weakened; the ownership oracle is now stable and
more precise. SIGN-OFF GRANTED.

Evidence: 39284a3; test_db_constraints.py:94-136 (side-DB @ 0001), :200-210 (assertions unchanged);
findings.md B-15 (time-bomb root cause).

---

## AMENDED 2026-07-05 — A3: Sign-off, route-enumeration robustness fix (commit ebf9c36)

**Verdict: APPROVED — oracle strength INCREASED (broader route visibility).**

Change: `_collect_api_routes` (`test_changeset_approve_guard.py:325-341`) recurses through
`_IncludedRouter.original_router.routes` to collect all leaf `APIRoute` objects under FastAPI
0.139+.

Oracle-strength analysis: assertions unchanged — no batch/bulk/multi changeset-approve route
(lines 362-366) AND exactly one `POST /changesets/{id}/approve` (lines 369-376). Before the fix, a
flat walk of `app.routes` would miss routes wrapped in `_IncludedRouter`, so a batch route hidden
inside an included router could evade the no-batch check (false green) and the single-id count could
read 0 (spuriously). Full recursion makes the no-batch prohibition see every route (strictly harder
to pass) and lets the single-id check actually find its target. This strengthens R5's structural
"no batch-approve endpoint MAY exist" oracle. SIGN-OFF GRANTED.

Evidence: ebf9c36; test_changeset_approve_guard.py:325-376; findings.md M4 note (assertions unchanged).

---

## AMENDED 2026-07-05 — A4: Sign-off, publish-guard edge correction to baselined→published (commit eddad19)

**Verdict: APPROVED — oracle CORRECTED; it now tests R17 for the right reason.**

Change: `TestPublishGating` (`test_replay.py:315-351`) exercises the replay guard on the
`baselined→published` edge, not the earlier RED target `approved_direction→published`.

Oracle-strength analysis: §4.1's publish edge is `baselined→published`
(`standard_version_sm.py:116`); `approved_direction→published` is an illegal skip asserted by R2
(§R2 scenario, TC-003). Testing the replay guard on the illegal edge was worthless: `transition`
raises `IllegalTransition` before any guard runs, so the old test would pass on edge-illegality and
prove nothing about `_require_replay_report`. The correction routes the test through the legal edge
where the guard actually executes: `test_publish_blocked_without_replay_report` asserts `GuardFailed`
on `baselined→published` with `replay_report_id=None` (lines 324-331), and
`test_publish_succeeds_after_replay_report_exists` asserts success once a persisted report id is
supplied (lines 333-351). The oracle now genuinely gates publish on replay existence. Consistent
with R2 (illegal-skip refusal) and R17. SIGN-OFF GRANTED.

Note: the full R17 §R17 scenario end-to-end (replay produced on entering approved_direction →
publish blocked until present) depends on the A1 wiring; this sign-off covers the unit/guard oracle.

Evidence: eddad19; test_replay.py:315-351; standard_version_sm.py:116; findings.md B-21.

---

## AMENDED 2026-07-05 — A5: Pre-authorization, fail-closed replay guard (upcoming amendment)

**Verdict: PRE-AUTHORIZED — the change STRENGTHENS the R17 oracle. Conditions below are binding.**

Proposed change (resolves code-review finding 1, HIGH): remove the `_REPLAY_ID_UNSET` sentinel
bypass (`standard_version_sm.py:43,60,87-89`) so `GuardInputs.replay_report_id` defaults to `None`
(fail-closed); update unit tests whose publish edge is incidental to pass an explicit
`replay_report_id=<uuid>`.

Oracle-strength analysis: today the sentinel default makes any caller that omits replay context
publish freely (`standard_version_sm.py:87-89` returns without raising) — a fail-open hole exactly
contrary to R17's MUST ("publish blocked until the 30-day replay is produced"). Defaulting to `None`
means the `baselined→published` guard fires unless a real report id is explicitly present: the
enforcement default becomes deny, which strengthens the oracle and closes the bypass.

Binding conditions for the sign-off to hold when executed:
1. The sentinel `_REPLAY_ID_UNSET` MUST be removed entirely (all three sites), not merely
   re-defaulted — leaving it preserves the fail-open path.
2. `test_replay.py:324-331` (`replay_report_id=None → GuardFailed`) MUST remain unchanged — it is
   the block-path oracle.
3. A test MUST assert that a bare `GuardInputs()` (no replay field supplied) now raises
   `GuardFailed` on `baselined→published` — this is the positive proof of fail-closed and MUST be
   added if not already present.
4. Any test given an explicit `replay_report_id=<uuid>` MUST be one whose subject is NOT the replay
   gate (e.g. a spine-walk reaching `published` to test something else); supplying a valid id there
   is legitimate setup, not oracle weakening. A test whose purpose IS the gate MUST NOT be handed a
   passing id to silence it.

If executed within these conditions the amendment strengthens, not weakens, the oracle: SIGN-OFF
PRE-GRANTED. Violating any condition voids this pre-authorization and requires re-review.

Impact on plan tasks: no build task invalidated; this is a verify-phase fix paired with A1 wiring.

Evidence: findings.md verify verdict finding 1 (standard_version_sm.py:43,60,87-89); §R17;
test_replay.py:315-351.

---

## Self-check (three dimensions; model-judged, advisory — not the human gate)

- completeness: all three dispatch tasks covered — A1 scope ruling; A2/A3/A4 the three test
  amendments; A5 the fail-closed pre-authorization. PASS.
- correctness: every sign-off cites a commit + file:line and reasons about assertion delta, not
  vibes; each verdict is mechanically checkable against the cited tests. PASS.
- consistency: no living Litmus spec under .forge/specs/ (greenfield, per spec-delta.md:3);
  rulings checked against spec-delta R2/R5/R17/R19/R20 and §4.1 edge table — no contradiction. PASS.
