# A11y Contract — WCAG 2.2 AA + WAI-ARIA APG (§8.7)

**Requirements:** R25 (DoD 6, DoD 7)  
**Spec:** §8.7 accessibility contract  
**Design:** design.md §"Affected components" (UI container)  
**Acceptance drills:**
[DoD 6 — Keyboard Drill](../acceptance/dod6-keyboard-drill.md) ·
[DoD 7 — Screen-Reader Drill](../acceptance/dod7-screenreader-drill.md)

---

## Baseline Standard

The Litmus UI MUST conform to **WCAG 2.2 Level AA** and **WAI-ARIA Authoring
Practices Guide (APG)** patterns. Conformance is a hard acceptance criterion
(DoD 6, DoD 7), not best-effort. Failures block the UAT gate.

---

## Diff Component — Triple Signal (R25)

Diff add/delete lines MUST convey change using three signals simultaneously.
Color alone is a non-conformance.

| Signal | Added line | Deleted line |
|--------|------------|-------------|
| Text prefix | `+` (literal text node) | `-` (literal text node) |
| Shading | green background | red background |
| Semantic element | `<ins>` | `<del>` |

**Implementation:** `src/litmus/web/` diff component templates.

Screen-reader announcement: `<ins>` is announced as "inserted" or "insertion
start" (VoiceOver) or "inserted" (NVDA). The `+`/`-` prefix text is
announced regardless of AT mode.

---

## Verdict Cells — Triple Encoding + Regression Marker (R25)

Verdict cells MUST encode pass/fail using three channels simultaneously.
A regression MUST add the `▼` marker with the numeric delta.

| Channel | PASS | FAIL | Regression (FAIL with delta) |
|---------|------|------|------------------------------|
| Text | "PASS" | "FAIL" | "FAIL" + numeric delta |
| Icon | checkmark glyph | cross glyph | `▼` (down-pointing triangle) |
| Color | green | red | red |

The `▼` character MUST be a text node (not a CSS pseudo-element) so screen
readers announce it. NVDA announces `▼` as "down-pointing triangle" or
the Unicode name; VoiceOver announces it as a character.

**Implementation:** verdict stamp component in `src/litmus/web/` templates.

---

## Async Completion — `aria-live="polite"` (R25)

Async state changes (run complete, guard met, approval arrived) MUST be
announced by the status live region without moving focus.

```html
<div role="status" aria-live="polite" aria-atomic="true">
  <!-- updated by polling response -->
</div>
```

- `aria-live="polite"` — announcement deferred until current speech finishes.
- `aria-atomic="true"` — the entire region is announced, not just the changed node.
- Focus MUST NOT move to the live region on update.
- Polling interval: 5 s with exponential backoff; stops at terminal state (BC3).

---

## Approval-Class Actions — Full-Page PRG (R25, BC3)

All approval-class actions (approve, return/reject, dual-sign) MUST use the
Post–Redirect–Get (PRG) pattern. No partial DOM swap (htmx swap) is permitted
for these actions.

**PRG flow:**

1. `POST /approvals` or `POST /inbox/{id}/return` from a full-page HTML form.
2. Server validates, writes, then issues a `303 See Other` redirect.
3. Browser follows redirect with `GET` — page fully reloads.
4. Focus lands on the page `<h1>` of the redirected page.

This ensures:

- The browser back button does not re-post the approval form.
- Screen readers announce the new page heading on arrival.
- The `version_token` hidden field is issued by the server on `GET` of the
  evidence page, proving the approver navigated through the evidence before
  submitting (§10 receipt-ritualization).

---

## No Scroll or Dwell Gating (R25)

No enable condition for any action MUST depend on scroll position or time
spent on the page. The Approve / Return buttons MUST be reachable immediately
via Tab navigation regardless of scroll state.

---

## Guard Status — Text Label Required (R25)

Guard status indicators MUST use text labels, not color classes alone.

| State | Required text | Optional glyph |
|-------|--------------|----------------|
| Met | "Met" | ✓ |
| Unmet | "Unmet" | ✗ |

Column headers on the guard table MUST carry `scope="col"` so screen readers
associate each data cell with its header.

---

## Keyboard Navigation Requirements (DoD 6)

The full approval flow — inbox → evidence → attestation → approve/return —
MUST be completable without a mouse.

Key checkpoints:

| Checkpoint | Requirement |
|------------|-------------|
| Inbox page loads | First focusable element receives focus via Tab |
| Inbox tab links | All tabs (pending/decided/audit) reachable via Tab |
| Pending item link | Tab-reachable; activatable via Enter |
| Item detail | Focus lands on page `<h1>` after navigation |
| Evidence sections | All reachable via Tab in logical DOM order |
| Approve button | Tab-reachable; activatable via Enter or Space |
| Return button | Tab-reachable; activatable via Enter or Space |
| Form submission | Full-page POST (page fully reloads — no partial swap) |
| Post-redirect focus | Lands on page heading of redirected page |

Visible focus rings MUST be present (WCAG 2.4.7 Focus Visible).

---

## Screen-Reader Navigation Requirements (DoD 7)

The four governance pages and the label form MUST be navigable with a
screen reader. The following must hold on each surface:

### Approval Inbox (`/inbox?tab=pending`)

- ARIA landmarks: `navigation` (labeled "Inbox tabs"), `main`, and a
  `region` labeled "Inbox items".
- Each inbox item status ("pending", "decided") is announced as text.
- Active tab carries `aria-current="page"`.

### Standard Overview (`/standards/{version_id}`)

- Guard table has `scope="col"` on all column headers.
- Guard status cells contain "Met" / "Unmet" text.
- Lifecycle diagram carries `aria-hidden="true"`; a text alternative
  describing the state sequence is present in the DOM.

### Run Report (`/runs/{run_id}/report`)

- Heading order: h1 "Run Report" → h2 "Slice Gate Verdicts" → h2 "Anomalies"
  → h2 "Full Evaluation Matrix".
- Aggregate row is wrapped in `<details>` (collapsed by default); summary
  text: `"aggregate (navigation only, not the decision basis)"`.
- PASS/FAIL verdict stamps are text nodes.
- Regression delta: `▼` + numeric value as text.
- Diff lines use `<ins>`/`<del>` with `+`/`-` prefix text.
- Async live region: `role="status"` + `aria-live="polite"`.

### Replay Report (`/replay/{version_id}/report`)

- "Direction Split" section uses labeled sub-columns for PASS→FAIL and
  FAIL→PASS counts.
- Per-slice flip distribution table has `scope="col"` headers.
- Case list table has `scope="col"` headers on all columns.
- Direction arrows (`→`) are text characters, not CSS content.

### SME Label Form (`/label/{token}`)

- Rubric side panel is an `<aside>` with `aria-labelledby` pointing to its
  heading (announced as "complementary" landmark).
- Progress indicator uses `role="progressbar"` with `aria-label="Items to label"`.
- Each item group is wrapped in `<fieldset>` with a `<legend>` naming the item.
- Dimension `<select>` elements are associated with a `<label for="">`.
- "Submit Labels" button carries a visible text label.
- Form uses `method="post"`; no auto-submit on option selection.

---

## Acceptance (DoD 6 / DoD 7)

DoD 6 is satisfied when the keyboard-only approval walkthrough drill passes
all 14 checklist items in
[docs/acceptance/dod6-keyboard-drill.md](../acceptance/dod6-keyboard-drill.md).

DoD 7 is satisfied when the screen-reader walkthrough drill passes all 18
checklist items in
[docs/acceptance/dod7-screenreader-drill.md](../acceptance/dod7-screenreader-drill.md).

Both drills are human-executed at the UAT gate and are not machine-verifiable.

---

## Related Docs

- [CLI Reference](cli-reference.md) — `litmus` command map
- [API Contract](api-contract.md) — HTTP endpoint shapes
- [DoD 6 Keyboard Drill](../acceptance/dod6-keyboard-drill.md) — UAT U6
- [DoD 7 Screen-Reader Drill](../acceptance/dod7-screenreader-drill.md) — UAT U7
