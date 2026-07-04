# Plan m3-labelform-core: litmus-impl-plan — M3 SME label form: signed-capability access + append-only submit (R24)
Budget: ~13k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED (4 blocks) | Wave: 1
Depends on: M3-T05 (annotation/assignment tables + blind view; m3-kappa-promote.md) | Milestone: M3
Task-ID range: M3-T03…M3-T39 (roadmap §3) | this file uses M3-T07, M3-T08
Stack: stack-python + stack-vanilla-web (SSR Jinja/htmx, BC3; 2-stack cap respected)

## Requirements owned by this file
| R | Scenario (spec-delta) | Impl task | TC (registered RED by the RED task) | Seed TC |
|---|-----------------------|-----------|-------------------------------------|---------|
| R24 | SME reaches the form only via a signed capability link (no CLI/SSO); a tampered/expired signature is rejected | M3-T07 | TC-M3-15 (capability signature) | (§8.5) |
| R24 | pre-submit edit allowed; after submit the label is append-only (correction goes through a new round) | M3-T08 | TC-M3-16 (append-only submit) | TC-019 |

Note: the disagreement queue (R24, TC-020) is owned by m3-labelform-review.md. The server-side
blind guarantee (R8/TC-013) is enforced in M3-T05's `annotator_view`; this form's GET delegates to
it (no re-join) — the RED test re-asserts blindness at the HTTP boundary.

## Task order (topological, wave=1)
1. **M3-T07r → M3-T07** — signed-capability access + SSR form render (per-item card + rubric side panel); depends on M3-T05 view service. Blocking (skippable=false): R24 exit criterion.
2. **M3-T08r → M3-T08** — append-only submit + pre-submit edit; depends on M3-T07's router/template; serialized (wave=1). Blocking (skippable=false).

## Verify discipline (progress-management §2)
Impl `<verify>` non-interactive, repo-root-relative, idempotent (FastAPI TestClient over an ephemeral/rolled-back DB fixture; the HMAC secret is injected via monkeypatch/config — no network). RED `<verify>` proves the gap and is NOT appended to `verified.list`.

<task id="M3-T07r" status="pending" files="tests/integration/test_label_form.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED integration tests that fail (for absence of the label-form router) proving a valid signed capability link renders the SME form, a tampered/expired signature is rejected (403/expired), and the rendered view exposes no co-annotator labels.</objective>
  <context>R24, R8 (blind boundary); design.md §"Affected components" (one label form), source spec §8.5 (簽名連結能力式存取; rubric 側欄); test-cases TC-019, TC-013. Author by test-engineer, forge-test-cases + forge-tdd.</context>
  <steps>1. `test_valid_capability_link_renders_form`: a correctly-signed token returns 200 with the per-item card + rubric side-panel markup. 2. `test_tampered_signature_rejected` and `test_expired_capability_rejected`: return 403/expired, no form. 3. `test_form_view_omits_co_annotator_labels`: the rendered/JSON view contains no co-annotator label field (delegates to M3-T05 `annotator_view`). 4. Register TC-M3-15 (capability signature) RED in test-cases.md mapped to R24 (and cross-ref TC-013 for the blind boundary). 5. Run to confirm RED for the right reason (missing route), not a typo.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-15 added RED to test-cases.md; do NOT append to verified.list; commit `test(web): RED label-form signed-capability access (M3-T07r)`.</done>
</task>

<task id="M3-T07" status="pending" files="src/litmus/web/capability.py NEW, src/litmus/web/label_form.py NEW, src/litmus/web/templates/label_form.html NEW, src/litmus/api/app.py" test-first="true" budget="~4.5k" skippable="false">
  <objective>Serve the SME label form only via a verified HMAC-signed capability link (scope + expiry), rendering per-item cards with a rubric side-panel and delegating item data to the blind annotator view, turning M3-T07r GREEN.</objective>
  <context>R24; design.md §"Approach" (SSR Jinja/htmx, BC3), §"CLI command map" (dataset label --assign issues the link); source spec §8.5; roadmap §M3; TC-M3-15. Consumes M3-T05 `annotator_view`.</context>
  <steps>1. capability.py: `sign(scope, ttl)` → token and `verify(token)` (HMAC over scope+expiry via config secret; reject tamper/expiry) — no SSO (BC4). 2. label_form.py: APIRouter `GET /label/{token}` verifies the token then renders `label_form.html` from `annotator_view` (blind). 3. label_form.html: semantic `<form>` that works without JS (progressive enhancement), per-item card (input/output + PASS/FAIL + reason + skip/flag), rubric anchors in a side panel, progress bar. 4. api/app.py: mount the web label router. 5. Run M3-T07r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q && uv run ruff check src/litmus/web/capability.py src/litmus/web/label_form.py && uv run mypy src/litmus/web</verify>
  <done>R24 (capability access) scenario passes; verify line appended to plan/verified.list; commit `feat(web): signed-capability SME label form render (M3-T07)`.</done>
</task>

<task id="M3-T08r" status="pending" files="tests/integration/test_label_form.py" test-first="true" budget="~2k" skippable="false">
  <objective>RED integration tests that fail (for absence of the submit route) proving a label can be edited before submit but becomes append-only after submit, with correction forced through a new round.</objective>
  <context>R24; source spec §8.5 (送出前上一題可改; 送出後 append-only, 更正走新一輪); test-cases TC-019. Author by test-engineer. Extends the M3-T07r test file (new functions).</context>
  <steps>1. `test_pre_submit_edit_allowed`: before submit, editing a draft label succeeds and overwrites the draft. 2. `test_submitted_label_is_append_only`: after submit, a mutation attempt on the submitted label is rejected (no in-place update) and a correction requires a new round row. 3. Assert the submitted annotation row is unchanged after the rejected mutation. 4. Register TC-M3-16 (append-only submit) RED in test-cases.md mapped to R24. 5. Run to confirm RED for the right reason.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q; test $? -ne 0</verify>
  <done>tests RED; TC-M3-16 added RED to test-cases.md; do NOT append to verified.list; commit `test(web): RED label-form append-only submit (M3-T08r)`.</done>
</task>

<task id="M3-T08" status="pending" files="src/litmus/web/label_form.py, src/litmus/web/templates/label_form.html, src/litmus/db/models.py, src/litmus/api/schemas/label.py" test-first="true" budget="~4.5k" skippable="false">
  <objective>Allow pre-submit edits then make a submitted label append-only (corrections open a new round), full-page PRG submit, turning M3-T08r GREEN.</objective>
  <context>R24; design.md §"Data model" (annotation.round/submitted_at from M3-T04/T05), source spec §8.5 + §8.7 (簽核類/送出動作全頁 PRG); roadmap §M3; TC-M3-16. Consumes the annotation table.</context>
  <steps>1. label_form.py: `POST /label/{token}/submit` writes the annotation; a submitted row is immutable — a later change is refused and only a new `round` row may be created. 2. models.py: enforce append-only on submitted annotations (submitted flag + guard; no UPDATE of a submitted row). 3. label_form.html: submit button + editable-until-submit state; PRG redirect after submit (native focus/history, R25 baseline). 4. schemas/label.py: submission request/response shapes. 5. Run M3-T08r → GREEN. 6. Append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_label_form.py -q && uv run ruff check src/litmus/web/label_form.py src/litmus/db/models.py && uv run mypy src/litmus/web</verify>
  <done>R24 (append-only) scenario passes; verify line appended to plan/verified.list; commit `feat(web): append-only label submit with pre-submit edit (M3-T08)`.</done>
</task>

## Coverage close-out (this file)
R24 (access + append-only arms) → M3-T07, M3-T08 → TC-M3-15, TC-M3-16 (seed TC-019). Blind boundary re-asserted here cross-refs R8/TC-013. Disagreement-queue arm of R24 → m3-labelform-review.md.
Seam flagged: full WCAG 2.2 AA + APG acceptance for the label form (triple-encoded verdicts, aria-live, keyboard-only, screen-reader drill) is R25, owned by M5 (roadmap §M5); this plan ships the semantic/PRG baseline only, not the a11y acceptance drill.
