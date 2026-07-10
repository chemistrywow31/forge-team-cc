# Plan m3-labelform-review: litmus-impl-plan — M3 disagreement queue after batch close (R24)
Budget: ~7k ≤ 50% usable ctx (32k) | Tasks: 1 impl + 1 RED (2 blocks) | Wave: 1
Depends on: M3-T04 (κ per dimension), M3-T05 (annotation table), M3-T07 (web router/templates) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T09
Stack: stack-python + stack-vanilla-web (SSR Jinja/htmx, BC3; 2-stack cap respected)

## Requirements owned by this file
| R | Scenario (spec-delta) | Impl task | TC (registered RED by the RED task) | Seed TC |
|---|-----------------------|-----------|-------------------------------------|---------|
| R24 | after batch close a disagreement queue opens with κ-failing dimensions first, showing dual labels side-by-side + rubric anchors; κ<0.6 raises a "needs rubric revision" action | M3-T09 | TC-M3-17 (queue order+anchors), TC-M3-18 (κ<0.6 rubric-revision) | TC-020 |

## Task order (topological, wave=1)
1. **M3-T09r → M3-T09** — disagreement queue; depends on M3-T04 (κ), M3-T05 (annotations), M3-T07 (web layer). Blocking (skippable=false): R24 disagreement-queue arm is an M3 exit criterion (roadmap §M3 Exit).

## Verify discipline (progress-management §2)
Impl `<verify>` non-interactive, repo-root-relative, idempotent (FastAPI TestClient over an ephemeral/rolled-back DB fixture; κ fixtures deterministic). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T09r" status="pending" files="tests/integration/test_label_form.py" test-first="true" budget="~2k" skippable="false">
  <objective>RED integration tests that fail (for absence of the disagreement route) proving the queue opens only after batch close, orders κ-failing dimensions first, shows dual labels side-by-side with rubric anchors, and raises a "needs rubric revision" action when κ<0.6.</objective>
  <context>R24; source spec §8.5 (歧見審視:批次關閉後開放; 歧見佇列 κ 未達維度優先; 逐題雙標並排+rubric 錨點; κ<0.6 → 標記需 rubric 修訂); test-cases TC-020. Author by test-engineer. Extends the label-form test file (new functions).</context>
  <steps>1. `test_disagreement_queue_closed_before_batch_close`: before close, the queue is unavailable/empty. 2. `test_disagreement_queue_kappa_failing_dimension_first`: after close, a κ-failing dimension appears before passing ones, with both annotators' labels side-by-side and rubric anchors present. 3. `test_kappa_below_0_6_raises_rubric_revision_action`: a dimension at κ<0.6 surfaces the "needs rubric revision" action. 4. Register TC-M3-17 (queue order+anchors) + TC-M3-18 (κ<0.6 action) RED in test-cases.md mapped to R24. 5. Run to confirm RED for the right reason.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-17/18 added RED to test-cases.md; do NOT append to verified.list; commit `test(web): RED disagreement queue kappa-first + rubric-revision (M3-T09r)`.</done>
</task>

<task id="M3-T09" status="pending" files="src/litmus/web/disagreement.py NEW, src/litmus/web/templates/disagreement_queue.html NEW, src/litmus/api/app.py" test-first="true" budget="~5k" skippable="false">
  <objective>Open a post-batch-close disagreement queue that orders κ-failing dimensions first, renders dual labels side-by-side with rubric anchors, and surfaces a "needs rubric revision" action for κ<0.6, turning M3-T09r GREEN.</objective>
  <context>R24; design.md §"Approach" (SSR), source spec §8.5 (歧見審視 flow), §9.4 (SME 參與 rubric 修訂); roadmap §M3; TC-M3-17/18. Consumes M3-T04 `compute_kappa` (per-dimension) + M3-T05 annotations + M3-T07 web layer.</context>
  <steps>1. disagreement.py: `build_queue(batch_id)` refuses before batch close; else ranks dimensions κ-ascending (κ-failing first), pairs each item's dual labels with rubric anchors, and marks κ<0.6 dimensions with a `needs_rubric_revision` action. 2. disagreement.py: APIRouter `GET /label/{token}/disagreement` rendering the queue. 3. disagreement_queue.html: side-by-side dual labels + each annotator's reason + rubric-anchor references (semantic markup, works without JS). 4. api/app.py: mount the disagreement router. 5. Run M3-T09r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q && uv run ruff check src/litmus/web/disagreement.py && uv run mypy src/litmus/web</verify>
  <done>R24 (disagreement queue) scenario passes; verify line appended to plan/verified.list; commit `feat(web): disagreement queue kappa-first with rubric anchors (M3-T09)`.</done>
</task>

## Coverage close-out (this file)
R24 (disagreement-queue arm) → M3-T09 → TC-M3-17, TC-M3-18 (seed TC-020). R24 access/append-only arms → m3-labelform-core.md. R24 now fully traced across the two label-form plans.
Seam flagged: the "needs rubric revision" action links to §9.4's SME rubric-revision flow, which is not in M3 scope — this plan raises the action/marker; wiring it to an actual rubric-revision round is a downstream (post-M3) capability, noted for the M4/M5 backlog.
