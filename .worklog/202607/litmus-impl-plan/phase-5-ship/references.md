# References — phase-5-ship (living-spec merge-back)

Change: litmus-impl-plan. Phase: 5 (ship-and-learn / merge-back). Author: spec-analyst.
Task: produce `.forge/specs/litmus.md` as the authoritative living spec by merging the change's
spec-delta + amendments against the external source spec.

## Sources consulted

- **Change spec-delta** — `/Users/wow/wrk/side_proj/forge-team-cc/.forge/changes/litmus-impl-plan/spec-delta.md`
  R1–R26 (all `## ADDED`; no MODIFIED/REMOVED), BC1–BC8 binding constraints, 3 open questions
  (all defaulted at spec gate). Greenfield — no prior living Litmus spec (verified below).
- **Change amendments** — `/Users/wow/wrk/side_proj/forge-team-cc/.forge/changes/litmus-impl-plan/amendments.md`
  A1 (scope ruling: end-to-end wiring), A2/A3/A4 (test-oracle sign-offs), A5 (fail-closed replay
  guard pre-authorization). Append-only, authored at verify gate 2026-07-05.
- **Change design** — `/Users/wow/wrk/side_proj/forge-team-cc/.forge/changes/litmus-impl-plan/design.md`
  Monolith+worker+single-Postgres approach; C4 components; DDL sketch; ADR-lite D-20260704-6..10.
  Used for context only (implementation nouns stay in design, not the living spec).
- **External source spec (READ-ONLY, not ours to edit)** —
  `/Users/wow/wrk/side_proj/t-team/litmus-system-spec.md` v0.2 (2026-07-04). §1–§13. Origin of the
  requirement content; superseded by this living spec for this repo's future changes. Section refs
  (§x.y) in the living spec point here for rationale.
- **HANDOFF (change checkpoint)** —
  `/Users/wow/wrk/side_proj/forge-team-cc/.forge/state/HANDOFF-litmus-impl-plan.json`
  UAT `/gate ship` (owner, 2026-07-10); M1–M5 complete, 49/49 verifies green, full suite 275 passed;
  gate_log (spec+plan approve); decisions_from_user; fix1_done/fix2_done/fix3_done/fix4_done
  (amendment landings with commits); no residual blockers (M3-T01 resolved).
- **Skills** — `.claude/skills/forge-write-spec/SKILL.md` (Archive section: "Merge deltas into
  living spec; living specs stay the single truth"), `.claude/skills/forge-handoff/SKILL.md`.

## Git-truth verification (git wins on conflict per handoff continuation rule)

- **A5 landed** — `litmus/src/litmus/statemachine/standard_version_sm.py`: Grep for `_REPLAY_ID_UNSET`
  → **no matches** (sentinel removed as A5 condition 1 required); `GuardInputs.replay_report_id: uuid.UUID | None = None`
  (line 53, fail-closed default); `_require_replay_report` raises `GuardFailed` when
  `replay_report_id is None` (lines 80-85). Confirms fix1_done commit 7f2f9a7 is real, not merely claimed.
- **A1 / fix3 landed** — HANDOFF fix3_done commit `15a182c` + M5-T04 in recent git log
  ("feat(api): wire publish/replay/baseline end-to-end per A1"); demo string records the five
  end-to-end behaviors persisting/resolving. Recorded as applied inline in R17/R19/R20.
- **fix2 / fix4** — HANDOFF fix2_done (`bc0df78`, round-trip standalone_verify ok=True) and
  fix4_done (`045c86d`, R6 DB trigger) — recorded against R20 and R6 respectively.

## No established reference found

- No prior living Litmus spec: `.forge/specs/` contained only `.gitkeep` (Glob verified) — consistent
  with spec-delta.md:3 "no living Litmus spec … verified". This merge-back creates the first one.
