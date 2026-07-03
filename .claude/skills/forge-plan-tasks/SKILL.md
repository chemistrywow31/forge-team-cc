---
name: forge-plan-tasks
description: Write context-budgeted plans of XML tasks with mandatory verify commands. Use in the plan phase after spec approval.
---
# Plan authoring

## Plan file template (.forge/changes/{change}/plan/plan-NN.md)
# Plan {NN}: {change-name} — {short scope}
Budget: {est-tokens} ≤ 50% usable ctx | Tasks: {n} (≤3) | Wave: 1
Depends on: plan-{NN-1} | Requirements: R1, R3

<task id="T1" files="src/a.go, src/a_test.go" skippable="false">
  <objective>{one sentence, testable}</objective>
  <context>R1; design.md §{sec}; test-cases TC-3</context>
  <steps>1. {concrete} 2. {concrete} (≤6)</steps>
  <verify>go test ./src/... -run TestA && golangci-lint run src/</verify>
  <done>R1 scenario passes; commit `feat(a): {summary} (T1)`</done>
</task>

## Hard rules
- 2-3 tasks per plan; ≤5 files per task; exact paths (mark NEW for
  creates); no "relevant files" — you decide now, by reading the map.
- <verify> is a runnable command producing pass/fail. "Manually check" is
  not a verify. No verify = invalid task.
- Pair every impl task with its RED task (test-engineer) on medium/large:
  RED task id T{n}r precedes T{n}.
- One refactor OR one feature per task, never both (revert safety).
- Overflow -> next plan file, never a 4th task.
- List task order + dependency reason in one line each.

## Format note
Task blocks are CONVENTION pseudo-XML, parsed by LLMs and pattern-matching
scripts — never by a strict XML parser. Write `&&`, quotes, and redirects
inside <verify> literally; do not escape.
