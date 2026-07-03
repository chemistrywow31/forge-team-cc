---
name: forge-debug
description: Hypothesis-driven debugging protocol — reproduce, evidence, ranked hypotheses, minimal fix. Use on any failure that survived 3 implementation attempts.
---
# Debug protocol

## Non-negotiable order
1 REPRODUCE — run the exact failing command. No repro = NEEDS_CONTEXT
  (report what you ran). Never fix blind.
2 EVIDENCE — failure tail, logs, `git log -3` on failing paths, last
  green commit (`git bisect` if cheap). Write down what you SEE, not
  what you suspect.
3 HYPOTHESES — ≤3, ranked by likelihood × probe cost. Each: "if true,
  {probe} will show {sign}".
4 PROBE — one hypothesis at a time, cheapest probe first. A probe is an
  observation (log line, single test, value inspect), not a fix attempt.
5 FIX — confirmed cause only; smallest change; rerun original failure +
  full <verify>; commit `fix({scope}): {root cause} (T{n})`.
6 LOG — worklog debug-log.md: symptom -> hypotheses -> evidence ->
  cause -> fix (retro mines this).

## Classic local-model-agent causes (check early)
- Tool-call omission upstream: a prior agent SAID it edited/ran but
  didn't (check git diff/history for the claimed change).
- Silent context truncation: file was read partially; re-read with
  offset/limit.
- Stale state: HANDOFF/plan references a path refactored mid-change.
- Environment drift: server restarted with different model/ctx (check
  canary log §13.4).

## Strike rule
3 hypotheses exhausted -> BLOCKED four-part report (symptom / tried /
state+last-good-commit / suggested probes). No round 4. No shotgun edits.
