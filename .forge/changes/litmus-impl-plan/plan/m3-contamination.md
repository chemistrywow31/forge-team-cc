# Plan m3-contamination: litmus-impl-plan — M3 golden-item contamination screening (R10)
Budget: ~7.5k ≤ 50% usable ctx (32k) | Tasks: 1 impl + 1 RED (2 blocks) | Wave: 1
Depends on: M3-T01 (golden_set/golden_item schema; m3-goldenset-judge.md) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T03

## Requirements owned by this file
| R | Scenario (spec-delta) | Impl task | TC (registered RED by the RED task) | Seed TC |
|---|-----------------------|-----------|-------------------------------------|---------|
| R10 | new item near-dup flagged by embedding similarity + memorization probe, not silently admitted (spec §5.1, §10) | M3-T03 | TC-M3-07 (embedding), TC-M3-08 (memorization) | TC-015 |

## Task order (topological, wave=1)
1. **M3-T03r → M3-T03** — contamination screen guards golden-item admission; independent of κ/label plans but serialized (wave=1). Blocking (skippable=false): R10 is an M3 exit criterion (roadmap §M3 Exit).

## Verify discipline (progress-management §2)
Impl `<verify>` is non-interactive, repo-root-relative (`cd litmus && …`), idempotent (ephemeral DB fixture; the fake embedder/probe are injected — no network per stack-python). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T03r" status="pending" files="tests/unit/golden/test_contamination.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED unit tests that fail (for absence of golden/contamination.py) proving a near-duplicate is flagged by embedding similarity and a recalled item is flagged by the memorization probe, and neither is silently admitted.</objective>
  <context>R10; design.md §"Data model" (golden_item embedding column), §"Risks" (contamination); test-cases TC-015. Author by test-engineer, forge-test-cases + forge-tdd.</context>
  <steps>1. Define a fake Embedder (Protocol impl) returning fixed vectors so a new item's vector is cosine-near an existing baseline item's → screen must flag near-dup. 2. Define a fake memorization probe where the target "recalls" a planted item verbatim → screen must flag. 3. Assert a distinct (low-similarity, non-recalled) item passes clean. 4. Assert a flagged item is NOT admitted to the set (returns a flag/rejection, not a silent insert). 5. Register TC-M3-07 (embedding) and TC-M3-08 (memorization) as RED rows in test-cases.md mapped to R10. 6. Run to confirm each fails for the right reason (import/attribute error), not a typo.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_contamination.py -q; test $? -ne 0</verify>
  <done>tests RED for the stated reason; TC-M3-07/08 added RED to test-cases.md; do NOT append to verified.list; commit `test(golden): RED contamination embedding+memorization screen (M3-T03r)`.</done>
</task>

<task id="M3-T03" status="pending" files="src/litmus/golden/contamination.py NEW, src/litmus/db/models.py, src/litmus/db/migrations/versions/m3c_contamination.py NEW, src/litmus/api/schemas/golden.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Screen every new golden item for contamination (embedding cosine similarity above threshold + memorization-probe recall) before admission, flagging matches instead of silently admitting, turning M3-T03r GREEN.</objective>
  <context>R10; design.md §"Data model" (golden_item embedding column, no vector DB — column-stored vectors), §"API surface", §"Risks & mitigations" (contamination); roadmap §M3; TC-M3-07/08. Consumes the M3-T01 golden schema.</context>
  <steps>1. models.py: add `embedding` (vector-as-array/JSONB) + `memorization_flag` columns to golden_item. 2. migration m3c_contamination.py adding both columns. 3. contamination.py: define an `Embedder` Protocol + `MemorizationProbe` Protocol (injected, no network); `screen(item, existing[], embedder, probe)` returns a result flagging near-dup (cosine ≥ threshold) or recalled items, and admission is refused for a flagged result. 4. schemas/golden.py: contamination screen result shape (matched_item_id, similarity, memorized: bool, admitted: bool). 5. Run M3-T03r → GREEN. 6. Append this task's verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_contamination.py -q && uv run ruff check src/litmus/golden/contamination.py src/litmus/db/models.py && uv run mypy src/litmus/golden</verify>
  <done>R10 scenario passes; verify line appended to plan/verified.list; commit `feat(golden): contamination embedding+memorization screen (M3-T03)`.</done>
</task>

## Coverage close-out (this file)
R10 → M3-T03 → TC-M3-07, TC-M3-08 (seed TC-015). No other R owned here.
Seam flagged: real embedder/probe providers are injected via config at build (adapter reuse from M2); this plan tests the screen logic with fakes only — the live provider wiring is an M3 integration follow-up, not a gate blocker.
