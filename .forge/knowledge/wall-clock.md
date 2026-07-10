# Wall-Clock Accounting (BC6)

Trends over ≥3 changes drive lane-tuning; single rows are anecdotes.

| Change | Lane | Tasks | Wall Time | In-Gates | Executing | Strikes | Blocked | Notes |
|--------|------|-------|-----------|----------|-----------|---------|---------|-------|
| cddn-ux-optimization | large | ~63 | ~24.5h | 16 (4 spec/plan + 12 per-req/milestone) | 20.5h | 2 escalations (hook path-policy, post-edit cross-repo) | 2 resolved in-flight | 56 cddn + 2 forge commits; done-noop × 2 (R-06, R-21 audit false-pos); SendMessage continuation × 8; model routing (haiku 5 + sonnet 48 + opus 4) held; cross-repo execution revealed hook assumptions (fixed e6a8515, eb36a96); test honesty caught at review gates (M1 F1, M2 F2); 19/19 reqs shipped, 5 OQ resolved, 2 parked v2, owner WIP u8 deferred |

## Escalation Log

### M3-T01r: path-policy glob gap (2026-07-10, resolved)
- **Agent**: test-engineer, task M3-T01r (RED: text index + e2e case)  
- **Symptom**: test-engineer 3× blocked by hook rejecting cddn/packages/backend/test/*.e2e-spec.ts  
- **Root**: test-engineer glob covered *.spec.ts + /tests/ but cddn uses /test/ (singular) + *-e2e-spec.ts (hyphenated)  
- **Fix**: M3-T00 (implementer micro) added **/*-spec.ts + **/test/** to path-policy.json test-engineer scope (commit e6a8515)  
- **Outcome**: BLOCKED → path-policy.json validated with jq; M3-T01r re-ran successfully  

### M3-T06r continuation: post-edit-quality cross-repo false-positives (2026-07-10, resolved)  
- **Agent**: test-engineer, task M3-T06r (RED: login redirect + auth-guard)  
- **Symptom**: cddn .tsx edits accumulated 122 strike markers from post-edit hook; 2nd edit same file → hook exit 2 per strike rule  
- **Root**: post-edit-quality.sh ran `npx eslint` from forge cwd on cddn files (outside $ROOT) → config-not-found → nonzero strikes; cddn has own lint oracle (per-task), hook overlap unnecessary  
- **Fix**: M3-T00b (implementer) added one-line guard after REL computation: file not under $ROOT → exit 0 (commit eb36a96); conductor cleared 122 stale .quality-strikes.* state files  
- **Outcome**: BLOCKED → resolved; functional test: cddn path exit=0 no eslint; internal forge path unchanged  
- **Learning**: Cross-repo execution (Forge in A, target in B) requires hook audit for single-repo assumptions (e.g. $ROOT, npm cwd, path-policy globs); root fixes durable, no rule changes needed  

### M1-T04r: mis-specified RED test (2026-07-09, resolved)  
- **Agent**: test-engineer, then implementer  
- **Symptom**: R-06 (SearchBar debounce) RED test used 310ms keystroke spacing, impossible to pass a 300ms debounce  
- **Root**: test-engineer did not verify RED logic against spec scenario before implementation dispatch  
- **Fix**: conductor caught (reference to SearchBar pre-existing debounce in codebase); test-engineer corrected 5a4ba16 → 97adfd3 (fast keystroke → single fetch characterization); revised RED passed current code  
- **Outcome**: R-06 marked done-noop with characterization test TC-R06-01 GREEN; zero implementer dispatch; lesson: RED tests need logic audit before impl gate  
- **Instinct**: I-20260710-02 (conf 0.6) and I-20260710-01 (conf 0.7)

---

| litmus-impl-plan | large | 63 total (9 infra T0*, 54 impl M1–M5) | ~8d (2026-07-02..10) | ~7h (spec 1h + plan 1h + code-review 2h + UAT 3h parked) | ~45h (discover 4h + specify 6h + plan 8h + build 20h wave=1) | 1 escalation (M3-T01 debugger, H1+H2 resolved) | 0 | 49/49 cumulative verify GREEN; 275 test suite GREEN; M3-T01 sa.Enum→postgresql.ENUM + D-B4 revision-pin fix; T0/T0b hook audit (path-policy, test-gate empty-plan guards); M5-T02 e2e file custody (D-B1 workaround); UAT parked 5d while cddn shipped (waiting-queue worked); dispatch-hygiene.md fresh-per-task held discipline; cross-validates cddn I-20260710-04 (hook audit) + I-20260710-07 (test honesty) |

## Escalation Log (Continued)

### M3-T01 (Debugger Run, 2026-07-04, Resolved)
- **Agent**: implementer → debugger  
- **Symptom**: M3-T01 (golden-set schema) failed 3× with DuplicateObject on enum CREATE  
- **Hypotheses**:
  - **H1**: sa.Enum(create_type=False) intended to suppress double-create, but SILENTLY DISCARDS flag (param valid only on postgresql.ENUM). Implementer correctly stopped at attempt 3.
  - **H2**: Debugger root cause: change sa.Enum → postgresql.ENUM (dialect-aware). BUT integration test assert `downstream_tables_absent` failed (M1-T02 authored at head=0001, M3 adds golden_set tables legally). Structural fix D-B4: test revision-pins to baseline, new assertions at latest head unweakened.
- **Fix**: Commit 39284a3 (D-B4 test restructure), 2abc962 (M3-T01 closure, postgresql.ENUM + checkfirst=True)
- **Outcome**: BLOCKED → resolved; validates EC-2 escalation ladder; **instinct I-20260712-01**: SQLAlchemy dialect params need dialect-typed verification at import time
- **Cross-validation**: cddn has no debugger escalations; litmus 1× validates ladder works under load

