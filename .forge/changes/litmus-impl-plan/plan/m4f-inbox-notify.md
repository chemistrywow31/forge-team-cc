# Plan M4f: litmus-impl-plan — approval inbox + event/notification layer
Budget: ~14k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4c (approve endpoint), M4e (report skeleton), M1 (domain tables)
Requirements: R22 (report pages read-only; only inbox+label form write; abort CLI-only), R26 (event table → email deep-link + weekly unresolved digest)

R → task → TC map:
- R22 → M4-T11 (web/templates/inbox.html, api/routers/inbox.py) → TC-M4-22a (report page has no abort control; read-only), TC-M4-22b (abort only via `litmus run abort <id>` CLI)
- R26 → M4-T12 (db migration event, api/services/notifications.py, workers/digest_worker.py) → TC-M4-26a (approval event → email deep-link to the single inbox item), TC-M4-26b (weekly unresolved-items digest)

Task order (wave=1):
1. M4-T11r → M4-T11: the approval inbox (first governance write surface) + read-only enforcement on report pages.
2. M4-T12r → M4-T12: event table + notifications fire on inbox events. Depends on M4-T11 (event subjects are inbox items).

Notes / flags:
- Event table ownership (F1 single-creator): the `event` table is created ONLY by M4-T12's NEW alembic
  migration (design §Data model `event`). Per the F1 DDL single-creator fix, the M1 baseline migration no
  longer creates `event`; M4-T12 is its sole creator. The VERIFY is a pytest on an ephemeral DB
  (create+migrate+teardown), never a one-shot migrate command, keeping it idempotent per progress-management §2.
- BC6: email deep-link is the MINIMUM channel and a deployment precondition (not optional). Tests assert the
  deep-link targets one inbox item; SMTP is stubbed (deterministic, no live send).

<task id="M4-T11r" status="pending" files="tests/integration/test_inbox_readonly.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert report pages expose no abort/write control and abort exists only as the CLI command.</objective>
  <context>R22; spec §8.1 + §8.4 (write surfaces = inbox+label form only; abort=CLI); design.md §"CLI command map" run abort; test-cases TC-M4-22a, TC-M4-22b. Author: test-engineer. Ephemeral DB fixture.</context>
  <steps>1. Register TC-M4-22a/22b RED. 2. Render a running-Run report page; assert NO abort/approve control present (read-only). 3. Assert the inbox page IS a write surface (approve/return controls on the evidence-rendered detail). 4. Assert `litmus run abort <id>` is the only abort path (CLI router present; no report endpoint). 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_inbox_readonly.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(web): RED report read-only + abort CLI-only (M4-T11r)`; do NOT append (RED verifies never enter verified.list).</done>
</task>

<task id="M4-T11" status="pending" files="src/litmus/web/templates/inbox.html NEW, src/litmus/api/routers/inbox.py NEW, tests/integration/test_inbox_readonly.py"
      test-first="true" budget="~5k">
  <objective>Implement the approval inbox as the governance write surface with report pages kept strictly read-only (abort CLI-only).</objective>
  <context>R22; spec §8.1/§8.3/§8.4; design.md §"Approach" SSR; test-cases TC-M4-22a/22b. Inbox detail reuses M4c approve endpoint; list page has no approve control (structural single-item review).</context>
  <steps>1. routers/inbox.py: `GET /inbox` (three tabs: pending/decided/audit), `GET /inbox/{id}` evidence-rendered detail (approve/return controls only here). 2. inbox.html: list has NO approve control; detail is the write surface. 3. Confirm report router (M4e) exposes no write/abort route. 4. Make M4-T11r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_inbox_readonly.py -q && uv run ruff check src/litmus/api/routers/inbox.py</verify>
  <done>R22 scenarios pass; TC-M4-22a/22b GREEN; append verify to plan/verified.list; commit `feat(web): approval inbox write surface, reports read-only (M4-T11)`.</done>
</task>

<task id="M4-T12r" status="pending" files="tests/integration/test_notifications.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert an approval-arrived event sends an email deep-link to the single inbox item and a weekly digest lists unresolved items.</objective>
  <context>R26 (BC6); spec §8.3 notification layer + §12 D-4; design.md §"Data model" event; test-cases TC-M4-26a, TC-M4-26b. Author: test-engineer. Ephemeral DB + stubbed SMTP.</context>
  <steps>1. Register TC-M4-26a/26b RED. 2. Fire an approval-arrived event; assert one email with a deep-link to that single inbox item (captured via SMTP stub). 3. Age an item >1 week; run digest job; assert a pending-items digest is produced. 4. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_notifications.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(api): RED event deep-link + weekly digest (M4-T12r)`; do NOT append (RED verifies never enter verified.list).</done>
</task>

<task id="M4-T12" status="pending" files="src/litmus/db/migrations/versions/m4_event.py NEW, src/litmus/api/services/notifications.py NEW, src/litmus/workers/digest_worker.py NEW, tests/integration/test_notifications.py"
      test-first="true" budget="~5k">
  <objective>Implement the event table + event-driven email deep-link and weekly unresolved-item digest.</objective>
  <context>R26 (BC6); spec §8.3 + §12 D-4; design.md §"Data model" event(id,kind,subject_id,due_at,delivered_at); test-cases TC-M4-26a/26b. This M4-T12 migration is the sole creator of the `event` table (F1 single-creator; M1 baseline does not create it).</context>
  <steps>1. Alembic migration m4_event.py creates the `event` table (kinds: approval_arrived/replay_ready/cooldown_expired/sla_overdue) — sole creator per F1. 2. notifications.py: on event → send email deep-link to the single inbox item (SMTP behind an interface, stubbed in test). 3. digest_worker.py: weekly job selects unresolved items → sends digest. 4. Make M4-T12r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_notifications.py -q && uv run ruff check src/litmus/api/services/notifications.py src/litmus/workers/digest_worker.py</verify>
  <done>R26 scenarios pass; TC-M4-26a/26b GREEN; append verify to plan/verified.list; commit `feat(api): event table + email deep-link + weekly digest (M4-T12)`.</done>
</task>
