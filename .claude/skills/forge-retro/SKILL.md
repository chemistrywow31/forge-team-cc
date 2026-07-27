---
name: forge-retro
description: Post-ship retrospective — instinct capture with confidence scoring, wall-clock accounting, promotion proposals. On-demand via /retro; recommended after large or surprising changes.
---
# Retrospective

## Inputs to mine
Change folder (plan vs actual), worklog phases, debug-log.md, review
verdicts, gate history in HANDOFF trail, git log for the change.

## Wall-clock row (BC6 — append to knowledge/wall-clock.md)
| change | lane | tasks | wall time | in-gates | executing | strikes | blocked |
Trends over ≥3 changes drive lane-tuning; single rows are anecdotes.

## Instinct format (knowledge/instincts.md — you are its only writer)
- [I-{yyyymmdd}-{n}] (conf 0.4) WHEN editing k8s manifests in deploy/
  DO run `kustomize build` before commit — evidence:
  .worklog/202607/rate-limit/build/debug-log.md
Rules: new instincts ≤0.5 · validated in a 2nd change -> 0.8 + propose
promotion (rule edit / skill edit / new hook) in your return · never
self-promote — human disposes · every instinct carries evidence paths ·
instincts unvalidated after 5 changes: propose deletion (stale guidance
is worse than none).

## What counts as a candidate
Repeated hook rejection (2+) · convention missing from codebase-map ·
prompt miss (agent ignored X -> X needs a format example, name the
prompt) · gate observations: what review caught that oracles missed
(and vice versa) — this feeds the BC1/BC2 catch-rate picture ·
wall-clock outliers with visible cause.

## Process deviations
Report worklog gaps, skipped gates, scope creep — neutral tone, file
evidence, no blame adjectives.
