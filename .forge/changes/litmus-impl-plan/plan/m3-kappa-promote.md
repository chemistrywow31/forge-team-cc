# Plan m3-kappa-promote: litmus-impl-plan — M3 κ + silver→gold promotion + server-controlled blind dual annotation (R8)
Budget: ~15k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED (4 blocks) | Wave: 1
Depends on: M3-T01 (golden_set/golden_item schema) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T04, M3-T05

## Requirements owned by this file
| R | Scenario (spec-delta) | Impl task | TC (registered RED by the RED task) | Seed TC |
|---|-----------------------|-----------|-------------------------------------|---------|
| R8 | κ=0.75 blocks silver→gold, κ shown vs 0.8 threshold; κ computed only at batch boundary | M3-T04 | TC-M3-09 (block), TC-M3-10 (batch-boundary-only) | TC-012 |
| R8 | server controls blind assignment + dual dispatch; one annotator's view never exposes the co-annotator's labels | M3-T05 | TC-M3-11 (blind), TC-M3-12 (server dual-assign) | TC-013 |

## Task order (topological, wave=1)
1. **M3-T04r → M3-T04** — κ compute + promotion guard; creates the annotation table every dual-annotation task reads; build first. Blocking (skippable=false): R8 exit criterion.
2. **M3-T05r → M3-T05** — server-controlled blind dual assignment; depends on M3-T04's annotation table; serialized (wave=1). Blocking (skippable=false). Hands the annotation/assignment tables + blind view service to the label-form plans (m3-labelform-*).

## Verify discipline (progress-management §2)
Impl `<verify>` non-interactive, repo-root-relative, idempotent (ephemeral/rolled-back DB fixture). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T04r" status="pending" files="tests/unit/golden/test_kappa.py NEW" test-first="true" budget="~2.5k" skippable="false">
  <objective>RED unit tests that fail (for absence of golden/kappa.py) proving κ is computed only at a closed batch boundary and that a set at κ=0.75 is blocked from silver→gold promotion with κ shown against the 0.8 threshold.</objective>
  <context>R8; design.md §"Data model" (golden_item.kappa, annotation labels), source spec §8.5 (κ 只在批次邊界計算); test-cases TC-012. Author by test-engineer, forge-test-cases + forge-tdd.</context>
  <steps>1. Build 2-annotator label fixtures per dimension yielding a known κ≈0.75 (Cohen's κ). 2. Assert computing κ on an open (not-closed) batch is refused/returns not-ready (batch-boundary-only). 3. Assert `promote_to_gold` on a κ=0.75 set is blocked and the refusal payload carries κ=0.75 vs threshold=0.8. 4. Assert a κ≥0.8 set promotes. 5. Register TC-M3-09 (block) + TC-M3-10 (batch-boundary-only) RED in test-cases.md mapped to R8. 6. Run to confirm RED for the right reason.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_kappa.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-09/10 added RED to test-cases.md; do NOT append to verified.list; commit `test(golden): RED kappa batch-boundary + gold-promotion guard (M3-T04r)`.</done>
</task>

<task id="M3-T04" status="pending" files="src/litmus/golden/kappa.py NEW, src/litmus/db/models.py, src/litmus/db/migrations/versions/m3d_annotation.py NEW, src/litmus/api/schemas/golden.py" test-first="true" budget="~5k" skippable="false">
  <objective>Compute inter-annotator κ only at batch close and block silver→gold promotion until κ≥0.8, returning a refusal carrying κ vs the 0.8 threshold, turning M3-T04r GREEN.</objective>
  <context>R8; design.md §"Data model" (golden_item.kappa; annotation labels JSONB), §"API surface", §"CLI command map" (dataset kappa|promote); source spec §8.5; roadmap §M3; TC-M3-09/10.</context>
  <steps>1. models.py: add `annotation(golden_item_id, annotator_id, dimension, label, round, batch_id, submitted_at)` + a `batch(id, golden_set_id, closed_at)` marker (or `closed` flag on golden_set). 2. migration m3d_annotation.py. 3. kappa.py: `compute_kappa(batch_id)` refuses when the batch is not closed, else Cohen's κ per dimension + aggregate; `promote_to_gold(set_id)` raises/refuses when κ<0.8 with a payload {kappa, threshold:0.8}. 4. schemas/golden.py: κ report + promotion-refusal shapes (same payload CLI+Web, R21). 5. Run M3-T04r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_kappa.py -q && uv run ruff check src/litmus/golden/kappa.py src/litmus/db/models.py && uv run mypy src/litmus/golden</verify>
  <done>R8 (κ/promotion) scenario passes; verify line appended to plan/verified.list; commit `feat(golden): kappa batch-boundary compute + gold-promotion guard (M3-T04)`.</done>
</task>

<task id="M3-T05r" status="pending" files="tests/unit/golden/test_assignment.py NEW" test-first="true" budget="~2.5k" skippable="false">
  <objective>RED unit tests that fail (for absence of golden/assignment.py) proving the server assigns two annotators blindly (dual dispatch is server-decided) and that one annotator's view never contains the co-annotator's labels.</objective>
  <context>R8; design.md §"Affected components" (server-controlled dispatch), source spec §8.5 (盲標與雙人分派由伺服端控制; CLI 模式結構上無法阻止互看); test-cases TC-013. Author by test-engineer.</context>
  <steps>1. Seed a golden_set with 2 annotators A,B and both parties' annotations. 2. Assert `assign_dual(set_id)` produces two server-created blind assignments (client supplies no co-annotator identity). 3. Assert `annotator_view(set_id, A)` returns A's items/labels only and structurally omits B's labels (key absent, not empty). 4. Assert the symmetric case for B. 5. Register TC-M3-11 (blind) + TC-M3-12 (server dual-assign) RED in test-cases.md mapped to R8. 6. Run to confirm RED for the right reason.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_assignment.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-11/12 added RED to test-cases.md; do NOT append to verified.list; commit `test(golden): RED blind dual-assignment view (M3-T05r)`.</done>
</task>

<task id="M3-T05" status="pending" files="src/litmus/golden/assignment.py NEW, src/litmus/db/models.py, src/litmus/db/migrations/versions/m3e_assignment.py NEW, src/litmus/api/schemas/label.py NEW" test-first="true" budget="~5k" skippable="false">
  <objective>Enforce server-controlled blind dual annotation: the server creates both annotator assignments and an annotator's view service structurally excludes the co-annotator's labels, turning M3-T05r GREEN.</objective>
  <context>R8; design.md §"Data model" (annotation table from M3-T04), §"API surface"; source spec §8.5 (blind/dual server-controlled); roadmap §M3; TC-M3-11/12. Consumes M3-T04's annotation table; hands the assignment table + blind view to m3-labelform-core.</context>
  <steps>1. models.py: add `assignment(id, golden_set_id, annotator_id, blind bool, dispatched_at)`. 2. migration m3e_assignment.py. 3. assignment.py: `assign_dual(set_id, annotators)` creates exactly two blind assignments server-side; `annotator_view(set_id, annotator_id)` returns only that annotator's items+own labels, never a co-annotator's labels (omit the field, do not null it). 4. schemas/label.py: annotator-view payload shape (blind — no co-annotator field exists in the schema). 5. Run M3-T05r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/golden/test_assignment.py -q && uv run ruff check src/litmus/golden/assignment.py src/litmus/api/schemas/label.py && uv run mypy src/litmus/golden</verify>
  <done>R8 (blind dual) scenario passes; verify line appended to plan/verified.list; commit `feat(golden): server-controlled blind dual-assignment view (M3-T05)`.</done>
</task>

## Coverage close-out (this file)
R8 → M3-T04 (κ/promotion) + M3-T05 (blind dual) → TC-M3-09/10/11/12 (seed TC-012, TC-013). No other R owned here.
Seam flagged: the blind guarantee is enforced in `annotator_view` (schema omits the co-annotator field); m3-labelform-core's GET endpoint MUST delegate to this service and never re-join annotations — the label-form RED test re-asserts the property at the HTTP boundary (TC-013 integration facet).
