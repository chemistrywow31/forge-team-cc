# Progress management: litmus-impl-plan (build-phase framework)

The contract every per-milestone `plan-NN.md` and every build agent conforms to. Source: CLAUDE.md
(conductor workflow, State), `forge-plan-tasks` SKILL, EC-2/EC-3/EC-5, `roadmap.md` (milestone/ID
ranges). Lane: large.

## 1. Task XML schema (milestone plans)

Milestone plans use the `forge-plan-tasks` template verbatim, extended with the fields this build
needs. Task blocks are CONVENTION pseudo-XML (LLM/regex-parsed, not a strict XML parser): write
`&&`, quotes, redirects literally inside `<verify>`; do not escape.

```
<task id="M{n}-T{nn}" status="pending" files="src/litmus/x.py NEW, tests/unit/test_x.py NEW"
      test-first="true" budget="~6k">
  <objective>one sentence, testable</objective>
  <context>R{ids}; design.md §{sec}; test-cases TC-{ids}</context>
  <steps>1. … 2. … (≤6, concrete)</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_x.py -q && uv run ruff check src/litmus/x.py</verify>
  <done>R{id} scenario passes; append verify to plan/verified.list; commit `feat(x): … (M{n}-T{nn})`</done>
</task>
```

Mandatory field semantics:
- `id` — milestone-prefixed per roadmap §3 (`M{n}-T{nn}`); RED task = impl id + `r`, authored by
  test-engineer, listed immediately before its impl task. Never restart numbering per plan file.
- `status` — `pending | in_progress | done`. Exactly one value; the executor flips `pending→in_progress`
  at start and `→done` only after `<verify>` passes in-session (never from memory; EC-3).
- `files` — EXACT repo paths from design.md source tree; each tagged `NEW` (create) or omitted
  (modify). ≤5 files/task; overflow → next plan file, never a 4th task.
- `test-first` — `true` on medium/large impl tasks (RED precedes GREEN per forge-tdd); `false` only for
  pure-scaffold tasks with no behavioral scenario (state it in `<objective>`).
- `verify` — ONE runnable pass/fail command block (see §2 rules). "Manually check" is invalid.
- `budget` — token estimate for the executing agent; plan-level sum ≤50% usable ctx (EC-5, §5).

## 2. The `verified.list` convention (owner-approved)

Single cumulative gate for the whole build:
- On task completion, the **implementer appends that task's exact `<verify>` command line to
  `litmus/plan/verified.list`** in the **same atomic commit** as the task's code (one task = one
  commit, CLAUDE.md Rule 6).
- The Stop-hook test-gate executes `verified.list` cumulatively (every prior task's verify re-runs on
  every stop) — this is the external oracle that catches regressions across milestones.
- Therefore every `<verify>` command MUST be:
  1. **non-interactive** — no prompts, no TTY, no `--watch`; exit code is the verdict.
  2. **repo-root-relative** — begin from repo root (e.g. `cd litmus && …`); no absolute or
     machine-specific paths, no reliance on prior `cd` state.
  3. **idempotent** — safe to re-run any number of times with no state mutation (read-only tests,
     ephemeral/rolled-back DB fixtures, `--create-db`/teardown inside the test, never a one-shot
     migration or seed that fails on second run).
- verified.list line format: `# M{n}-T{nn}` comment line then the verify command, appended in order.
- A verify that violates 1–3 is a plan-checker reject; fix the command, not the gate.

## 3. DoD ↔ milestone ↔ task-range traceability matrix (skeleton)

Plan authors fill the `Task IDs` column as they author each milestone's tasks; the conductor keeps this
current at every gate. See roadmap §4/§5 for the R/DoD→milestone allocation.

| DoD | Requirement(s) | Milestone | Task IDs (fill at plan authoring) | UAT | Status |
|-----|----------------|-----------|-----------------------------------|-----|--------|
| DoD 1 | R1, R5 | M2 | M2-T__ … | U2 | pending |
| DoD 2 | R3 | M4 | M4-T__ … | U1 | pending |
| DoD 3 | R18 | M4 | M4-T__ … | U4 | pending |
| DoD 4 | R17 | M5 | M5-T__ … | U5 | pending |
| DoD 5 | R20 | M5 | M5-T__ … | U3 | pending |
| DoD 6 | R25 | M5 | M5-T__ … | U6 | pending |
| DoD 7 | R25 | M5 | M5-T__ … | U7 | pending |

Companion R-coverage matrix (all 26): each milestone plan MUST list, in its header, the R-ids it owns
(roadmap §4) and map each to ≥1 task id and ≥1 TC in `test-cases.md` (forge-test-cases: every R gets a
case BEFORE impl). A milestone plan whose owned R lacks a task or a TC is a plan-checker reject.

## 4. Build-phase HANDOFF.json update contract

`.forge/state/HANDOFF.json` is updated BEFORE announcing any gate/transition (CLAUDE.md Rule 7/State).
During build, after every task completion the conductor updates:
- `lane`: "large"; `phase`: "build"; `current_milestone`: "M{n}"; `current_plan`: "plan-NN";
- `current_task`: "M{n}-T{nn}" (the in_progress task, or null between tasks);
- `completed_tasks`: append `{ "id": "M{n}-T{nn}", "commit": "<hash>", "verify": "<cmd>" }` —
  commit hash is VERIFIED via `git log` (git wins on conflict), never claimed from memory;
- `pending_gate`: the next human gate id, or null; `blockers`: [] or the four-part BLOCKED report ref;
- `next_action`: the single next task/dispatch.
`STATE.md` (human-readable position) is updated in the same step. Any session must be resumable from
HANDOFF.json + `git log` alone; resume-via-serialization is forbidden (context-management.md).

## 5. Build execution rules (binding)
- **Wave = 1**: exactly one build agent at a time; per task test-engineer (RED) → implementer (GREEN,
  atomic commit + verified.list append) → hooks are the oracle. Never dispatch two build agents in
  parallel (CLAUDE.md).
- **3-strike escalation (EC-2)**: a task failing its oracle gets ONE changed-approach retry (never a
  rerun of the same approach); 3rd consecutive distinct-hypothesis failure → debugger; debugger
  exhausted → stop lane, four-part BLOCKED report, log to `.forge/knowledge/wall-clock.md`.
- **≤50% context budget per plan (EC-5)**: sum of task `budget` in one `plan-NN.md` ≤ 50% usable ctx
  (assume 32K usable until the spike updates this). Overflow → new plan file, never a 4th task.
- **External oracle decides (EC-3)**: `status="done"` only after `<verify>` passes in-session; the
  implementer never self-ships — code-reviewer reviews the diff vs spec, human gates decide ship/hold.
- **Atomic commit format**: `{type}({scope}): {summary} (M{n}-T{nn})`; `git push` is human-only.
