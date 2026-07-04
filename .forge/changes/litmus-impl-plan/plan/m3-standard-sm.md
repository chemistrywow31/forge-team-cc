# Plan m3-standard-sm: litmus-impl-plan — M3 StandardVersion self-advance guard, R7 (state-machine arm)
Budget: ~7k ≤ 50% usable ctx (32k) | Tasks: 1 impl + 1 RED (2 blocks) | Wave: 1
Depends on: M1 (statemachine/standard_version_sm.py + domain/) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T06

## Requirements owned by this file
| R | Scenario (spec-delta) | Impl task | TC (registered RED by the RED task) | Seed TC |
|---|-----------------------|-----------|-------------------------------------|---------|
| R7 (SM arm) | AI/service draft cannot self-advance past `in_review` without a human Owner sign-off; a human Owner advances it | M3-T06 | TC-M3-13 (AI blocked), TC-M3-14 (human Owner advances) | TC-010 |

Note: R7's **ground_truth arm** (human-only golden ground_truth writer) is owned by M3-T01 in
m3-goldenset-judge.md (TC-M3-03 / seed TC-011). This file closes R7's second arm; together they
fully trace R7.

## Task order (topological, wave=1)
1. **M3-T06r → M3-T06** — actor/role guard on the M1 StandardVersion state machine; independent of the golden/label plans. Blocking (skippable=false): R7 (SM arm) is an M3 exit criterion.

## Verify discipline (progress-management §2)
Impl `<verify>` non-interactive, repo-root-relative, idempotent (pure state-machine unit tests — no DB mutation). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T06r" status="pending" files="tests/unit/statemachine/test_standard_version_sm.py" test-first="true" budget="~2k" skippable="false">
  <objective>RED unit tests that fail (for absence of the actor/role guard) proving an AI/service-authored draft cannot transition past `in_review` without a human Owner, and that a human Owner sign-off does advance it.</objective>
  <context>R7 (SM arm); design.md §"Data model" (standard_version.state, §4.1 graph), source spec §4.1/F1 (AI drafts, human finalizes; AI never Approver); test-cases TC-010. Author by test-engineer, forge-test-cases + forge-tdd. This M1 test file is EXTENDED (new functions appended, existing TC-003/004 untouched).</context>
  <steps>1. Add `test_ai_draft_blocked_past_in_review_without_human`: transition `in_review → approved_direction` with an AI/service actor is rejected and state stays `in_review`. 2. Add the service-account variant (same rejection). 3. Add `test_human_owner_advances_past_in_review`: same transition with a human Owner actor succeeds. 4. Register TC-M3-13 (AI blocked) + TC-M3-14 (human Owner advances) RED in test-cases.md mapped to R7. 5. Run to confirm RED for the right reason (missing actor param / guard), not a typo.</steps>
  <verify>cd litmus && uv run pytest tests/unit/statemachine/test_standard_version_sm.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-13/14 added RED to test-cases.md; do NOT append to verified.list; commit `test(sm): RED AI-draft self-advance guard (M3-T06r)`.</done>
</task>

<task id="M3-T06" status="pending" files="src/litmus/statemachine/standard_version_sm.py, src/litmus/domain/actor.py NEW" test-first="true" budget="~5k" skippable="false">
  <objective>Add an actor/role guard to the StandardVersion state machine so the `in_review → approved_direction` transition requires a human Owner and rejects any AI/service actor, turning M3-T06r GREEN.</objective>
  <context>R7 (SM arm); design.md §"Proposed source tree" (statemachine/, domain/), source spec §4.1/F1/§2.1 (AI Consulted only, never Accountable/Approver); roadmap §M3; TC-M3-13/14. Builds on the M1 state machine.</context>
  <steps>1. domain/actor.py: define `ActorKind` (human, ai, service) + `Role` (owner, reviewer, sme) — if the M1 domain already defines these, extend rather than duplicate. 2. standard_version_sm.py: thread an `actor` argument into the transition API; guard `in_review → approved_direction` (and any advance out of `in_review`) to require `actor.kind == human and Role.owner`. 3. Reject AI/service actors with an illegal-actor error, leaving state unchanged (mirror the existing illegal-transition error shape). 4. Keep every M1 guard (κ, illegal-transition) intact — this is an additive guard, not a rewrite. 5. Run M3-T06r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/statemachine/test_standard_version_sm.py -q && uv run ruff check src/litmus/statemachine/standard_version_sm.py src/litmus/domain/actor.py && uv run mypy src/litmus/statemachine</verify>
  <done>R7 (SM arm) scenario passes; verify line appended to plan/verified.list; commit `feat(sm): human-Owner self-advance guard for AI drafts (M3-T06)`.</done>
</task>

## Coverage close-out (this file)
R7 (SM arm) → M3-T06 → TC-M3-13, TC-M3-14 (seed TC-010). R7 (ground_truth arm) traced in m3-goldenset-judge.md (M3-T01 / TC-M3-03). R7 both arms now covered.
Seam flagged: the actor identity is supplied by the API/CLI caller (no SSO in MVP, BC4); this plan guards the transition given an actor — authenticating that the actor truly is a human Owner is an API-auth concern deferred to the caller layer, consistent with the enforcement-at-API/DB principle (R21).
