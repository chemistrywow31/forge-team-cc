# Plan m3-seed-synthetic: litmus-impl-plan — M3 synthetic worked-example standard seed (Q2)
Budget: ~6.5k ≤ 50% usable ctx (32k) | Tasks: 1 impl + 1 RED (2 blocks) | Wave: 1
Depends on: M3-T01 (golden schema + provenance cap), M1 (standard/spec_dimension schema) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T10

## Requirements / decisions owned by this file
| Item | Scope (spec/roadmap) | Impl task | TC (registered RED by the RED task) |
|------|----------------------|-----------|-------------------------------------|
| Q2 (open question 2) | ship the *machinery + test fixture*: a synthetic worked-example standard (standard + spec dimensions + golden_set with synthetic items ≤40% cap); the real first standard is an owner build-time input | M3-T10 | TC-M3-19 (seed idempotent + provenance=synthetic), TC-M3-20 (seeded share respects ≤40% cap) |
| roadmap §6 | finalize `scripts/dev-bootstrap.sh` (skeleton from M1) to invoke the seed | M3-T10 | (covered by TC-M3-19 idempotency) |

Note: this seed is the **synthetic worked example only** (spec-delta open question 2 default,
D-20260704-4); it is NOT a real standard. It is required by roadmap §M3's interface hand-off to M4
("the synthetic worked-example standard — the inputs a meaningful regression Run scores against").

## Task order (topological, wave=1)
1. **M3-T10r → M3-T10** — seed machinery + fixture; depends on M3-T01 provenance/cap + M1 standard schema; independent of the label/κ plans. Blocking (skippable=false): M4 needs a scoreable standard (roadmap §M3 interface).

## Verify discipline (progress-management §2)
Impl `<verify>` non-interactive, repo-root-relative, idempotent — the seed uses upsert-on-conflict so a re-run mutates nothing (this is mandatory because `verified.list` re-runs every prior verify on every Stop; a one-shot seed that fails on second run is a plan-checker reject). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T10r" status="pending" files="tests/integration/test_seed_synthetic.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED integration tests that fail (for absence of the seed module) proving the synthetic worked-example seed is idempotent (re-run mutates nothing), tags every seeded golden item provenance=synthetic, and keeps the seeded synthetic share within the ≤40% cap.</objective>
  <context>Q2 (spec-delta open question 2), R9 (cap reused); design.md §"Downstream deliverable inventory" (synthetic worked example), roadmap §6; test-cases — new. Author by test-engineer, forge-test-cases + forge-tdd. Consumes M3-T01 provenance/cap.</context>
  <steps>1. `test_seed_is_idempotent`: running the seed builder twice against an ephemeral DB leaves identical row counts/state (upsert, no duplicate). 2. `test_seeded_items_are_synthetic_provenance`: every seeded golden item carries provenance=synthetic. 3. `test_seed_respects_synthetic_cap`: the seeded set's synthetic share is ≤40% (or the builder composes production/expert placeholders so the cap holds), reusing M3-T01 `enforce_synthetic_cap`. 4. Register TC-M3-19 (idempotent + provenance) + TC-M3-20 (cap) RED in test-cases.md mapped to Q2/R9. 5. Run to confirm RED for the right reason (missing module).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_seed_synthetic.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-19/20 added RED to test-cases.md; do NOT append to verified.list; commit `test(seed): RED synthetic worked-example idempotent + cap (M3-T10r)`.</done>
</task>

<task id="M3-T10" status="pending" files="src/litmus/golden/seed.py NEW, scripts/seed-synthetic-standard.py NEW, scripts/dev-bootstrap.sh" test-first="true" budget="~4.5k" skippable="false">
  <objective>Ship an idempotent synthetic worked-example standard seed (standard + spec dimensions + golden_set with provenance-tagged items within the ≤40% synthetic cap) and finalize dev-bootstrap.sh to invoke it, turning M3-T10r GREEN.</objective>
  <context>Q2 (spec-delta), R9 (cap); design.md §"Proposed source tree" (scripts/seed-synthetic-standard.py, golden/), roadmap §6 (dev-bootstrap final in M3); TC-M3-19/20. Reuses M3-T01 provenance + M1 standard schema.</context>
  <steps>1. golden/seed.py: `build_synthetic_worked_example(session)` upserts a standard + spec_dimensions + a golden_set with items whose provenance is set (synthetic ≤40%, remainder placeholder production/expert), reusing `enforce_synthetic_cap`; idempotent via on-conflict upsert. 2. scripts/seed-synthetic-standard.py: thin `__main__` entry calling `build_synthetic_worked_example` against the configured DB. 3. scripts/dev-bootstrap.sh: finalize (per roadmap §6) to run migrations then invoke the seed script. 4. Keep the script thin — logic lives in golden/seed.py so it is unit-testable. 5. Run M3-T10r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_seed_synthetic.py -q && uv run ruff check src/litmus/golden/seed.py && uv run mypy src/litmus/golden</verify>
  <done>Q2 machinery ships + dev-bootstrap invokes it; verify line appended to plan/verified.list; commit `feat(seed): synthetic worked-example standard + dev-bootstrap finalize (M3-T10)`.</done>
</task>

## Coverage close-out (this file)
Q2 → M3-T10 → TC-M3-19, TC-M3-20; roadmap §6 dev-bootstrap final → M3-T10. No R1–R26 owned exclusively here (R9's cap is owned by M3-T01; this seed reuses it).
Seam flagged: this is the synthetic worked example ONLY — the real first standard and its human ground truth are owner build-time inputs (spec-delta open question 2, D-20260704-4), confirmed at build start, out of this planning package's scope.
