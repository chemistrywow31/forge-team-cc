---
name: forge-plan-tasks
description: Write plans of XML tasks sized to one implementer dispatch, with mandatory verify commands and a built-in 8-point self-check. Use in the plan phase after requirement confirmation.
---
# Plan authoring

## Plan file template (.forge/changes/{change}/plan/plan-NN.md)
# Plan {NN}: {change-name} — {short scope}
Sizing: ONE implementer dispatch | Tasks: {n} (2-5) | Wave: 1
Depends on: plan-{NN-1} | Requirements: R1, R3

<task id="T1" files="src/a.go, src/a_test.go" skippable="false">
  <objective>{one sentence, testable}</objective>
  <context>R1; design.md §{sec}; test-cases TC-3</context>
  <steps>1. RED: write failing test for TC-3  2. {concrete}  (≤6)</steps>
  <verify>go test ./src/... -run TestA && golangci-lint run src/</verify>
  <done>R1 scenario passes; commit `feat(a): {summary} (T1)`</done>
</task>

## Hard rules
- 2-5 tasks per plan = ONE implementer dispatch (≈1-2h focused work); ≤8 files per
  task; exact paths (mark NEW; include test files); no "relevant files".
- <verify> is a runnable command producing pass/fail. "Manually check" is not a verify.
- Step 1 of every impl task is the RED step naming TC ids.
- One refactor OR one feature per task, never both. Overflow → next plan file.
- Task blocks are convention pseudo-XML: write `&&`, quotes, redirects literally.

## Self-check (run before returning; state all 8 as PASS/FAIL + one evidence line)
1 verify-completeness — every <verify> runnable, produces pass/fail
2 dispatch-sizing — 2-5 tasks, no task >8 files
3 path-exactness — spot-check ≥3 paths via glob/read; cite what you saw
4 spec-coverage — every R-id maps to ≥1 task; list orphans
5 dependency-order — topological, no forward refs
6 scope-discipline — every task traces to an R-id; no gold-plating
7 rollback-safety — commits independently revertable
8 test-first — every impl task opens with a RED step naming TC ids

Any FAIL → fix the plan and re-check ONCE. Still failing → BLOCKED (do not ship a
plan you cannot pass). On high-risk changes the reviewer re-audits the plan against
this same list.
