# DoD 7 — Screen-Reader Walkthrough Drill

**Drill type:** human-executed at the UAT gate. Results are recorded in the UAT gate
log. This script does NOT enter `verified.list`.

**UAT reference:** U7 [R25, DoD 7] — "With a screen reader, walk the four pages + label
form. Are diff add/del, PASS/FAIL verdicts, guard status, and async-completion
announcements all perceivable without relying on color? YES/NO."

**Requirement:** R25 (WCAG 2.2 AA, WAI-ARIA APG, spec §8.7, DoD 7).

**Related drill:** docs/acceptance/dod6-keyboard-drill.md (UAT U6).

---

## Prerequisites

Before starting this drill, confirm all of the following:

- [ ] The Litmus acceptance environment is running (see `scripts/acceptance-env.sh`).
- [ ] A screen reader is active and configured. Supported options:
    - macOS: VoiceOver (Cmd+F5 to enable; Ctrl+Option to use VO keys)
    - Windows: NVDA (free; download from nvaccess.org) or JAWS
    - Linux: Orca
- [ ] A browser compatible with your screen reader is open:
    - VoiceOver: Safari (preferred) or Chrome
    - NVDA/JAWS: Chrome or Firefox
- [ ] The screen reader speech output is audible (or connected to a braille display).
- [ ] Visual display is optional; this drill verifies non-color perception.
- [ ] Synthetic approval data has been seeded: `litmus seed synthetic-approval`.
- [ ] A pending approval item, a completed run report, a replay report, and a standard
  overview are available in the system.

**Reading mode:** use your screen reader's "browse mode" (virtual cursor / reading mode)
to navigate by headings (H key), landmarks (D key in NVDA), and tables (T key).

---

## Page 1 — Approval Inbox (`/inbox?tab=pending`)

### Step 1.1 — Load the Inbox and identify landmarks

Action: Navigate to `http://localhost:8000/inbox?tab=pending`. With the screen reader
active, press the landmark navigation shortcut (NVDA: D; VoiceOver: VO+U then select
Landmarks; Orca: Alt+Shift+L) to list all ARIA landmarks.

Expected result: The screen reader announces the following landmarks:
  - `navigation` region labeled "Inbox tabs"
  - `main` region (the page body)
  - `region` or `section` labeled "Inbox items"

No unlabeled or duplicate main regions are announced.

Pass / Fail: ___

---

### Step 1.2 — Navigate inbox tab links

Action: Press H to jump to headings, then Tab through the tab link bar
("pending", "decided", "audit").

Expected result: Each tab link is announced with its label text and current state.
The active tab is announced as "pending, current" or similar (aria-current="page").
No link is announced without a name.

Pass / Fail: ___

---

### Step 1.3 — Navigate the inbox item list

Action: Press Tab or use the browse cursor to navigate through the list of inbox
items under the "Inbox items" region.

Expected result: Each item is announced with its subject text and status
(for example: "ChangeSet CS-17 approval, link"). Status ("pending", "decided") is
announced via text — not conveyed by color alone.

Pass / Fail: ___

---

## Page 2 — Standard Overview (`/standards/{version_id}`)

### Step 2.1 — Load the Standard Overview and navigate guard table

Action: Navigate to `/standards/sv-001` (or the version ID of a seeded standard).
Press T to navigate to the Guard Checks table.

Expected result: The screen reader announces the table caption or heading "Guard
Checks". Column headers are announced for each data cell: "Guard", "Value",
"Threshold", "Gap", "Source", "Next Actor", "Status".

Pass / Fail: ___

---

### Step 2.2 — Verify guard status is perceivable without color

Action: Navigate through the guard rows using the table reading commands
(NVDA: Ctrl+Alt+Arrow; VoiceOver: VO+Arrow inside table).

For each guard row, confirm:
  (a) The guard name is announced (e.g. "kappa").
  (b) The status is announced as text: "Met" (with a checkmark glyph ✓) or
      "Unmet" (with a cross glyph ✗) — NOT as a color class alone.
  (c) Numeric value and threshold are announced.

Expected result: A guard that is not met is announced with "Unmet" or "✗ Unmet" text.
A guard that is met is announced with "Met" or "✓ Met" text. No guard status is
communicated exclusively by background color or CSS class.

Pass / Fail (a): ___ Pass / Fail (b): ___ Pass / Fail (c): ___

---

### Step 2.3 — Verify lifecycle reference is supplemental, not primary

Action: Press H to jump to the "Lifecycle Reference (legend only)" heading.

Expected result: The screen reader announces the heading. The lifecycle diagram
(ASCII art arrows) is marked `aria-hidden="true"` and is NOT announced. The
following paragraph (lifecycle-text element) IS announced and describes the states
in text form: "draft → in_review → ... → retired".

Pass / Fail: ___

---

## Page 3 — Run Report (`/runs/{run_id}/report`)

### Step 3.1 — Load the Run Report and confirm verdict-first structure

Action: Navigate to a Run report URL (for example `/runs/R-42/report`). Press H to
navigate headings in order.

Expected result: Heading order is:
  1. "Run Report" (h1)
  2. "Slice Gate Verdicts" (h2) — FIRST content heading
  3. "Anomalies" (h2)
  4. "Full Evaluation Matrix" (h2)
  5. "aggregate (navigation only, not the decision basis)" (summary inside `<details>`)

The verdicts section appears BEFORE the matrix. The aggregate is collapsed at the end.

Pass / Fail: ___

---

### Step 3.2 — Verify PASS/FAIL verdicts are perceivable without color

Action: Navigate to the "Slice Gate Verdicts" section. Read each verdict block.

Expected result: For each verdict, the screen reader announces:
  - The slice name and dimension (e.g. "core / coherence")
  - The verdict stamp as text: "PASS" or "FAIL"
  - If a regression: the numeric delta value and the "▼" marker
    (announced as a character or "down-pointing triangle", not silence)
  - The paired conclusion (e.g. "no regression detected")

NO verdict is communicated solely by color (green / red CSS class).

Pass / Fail: ___

---

### Step 3.3 — Verify diff add/del is perceivable without color

Action: If the Run Report includes a diff component (change diff section), navigate
to it.

Expected result: Each added line is announced with:
  - A "+" prefix text (not CSS ::before — actual text node)
  - The semantic element <ins> announced as "added" by the screen reader
    (VoiceOver: "insertion start"; NVDA: may announce "inserted" depending on mode)
  
  Each removed line is announced with:
  - A "-" prefix text
  - The semantic element <del> announced as "deleted" or "removed"

Color alone (green for add, red for delete) is NOT the only signal.

Pass / Fail: ___

---

### Step 3.4 — Verify aggregate row is collapsed and labeled non-decisional

Action: Navigate to the end of the Full Evaluation Matrix section. Find the
`<details>` element.

Expected result: The screen reader announces the disclosure widget as "collapsed"
(or "button, collapsed"). The summary text is announced as: "aggregate (navigation
only, not the decision basis)". The aggregate is NOT expanded by default.

Pass / Fail: ___

---

### Step 3.5 — Verify async-completion announcement (live region)

Action: If a Run is in progress on this page (status: "running"), wait for the
status to change to "passed" or "failed" via polling. Alternatively, trigger an
async update via the test harness: `litmus seed run-complete-event`.

Expected result: When the Run status changes (async polling update fires), the
screen reader announces the completion message WITHOUT moving focus
(e.g. "Run R-42 finished"). The announcement is polite — it does not interrupt
ongoing speech. Focus remains on the user's current position.

This verifies `aria-live="polite"` on the live region component.

Pass / Fail: ___

---

## Page 4 — Replay Report (`/replay/{version_id}/report`)

### Step 4.1 — Load the Replay Report and navigate direction-split section

Action: Navigate to a Replay Report URL (for example `/replay/sv-002/report`).
Press H to jump to "Direction Split".

Expected result: The screen reader announces the heading "Direction Split". Within
this section, two sub-columns are present and each is labeled:
  - "PASS → FAIL (stricter)" — with count and base announced as table cells
  - "FAIL → PASS (lenient)" — with count and base announced

The arrows "→" are announced as "arrow" or "right arrow" (not silence).
The "Flip rate" value is announced as text (for example "Flip rate: 8%").

Pass / Fail: ___

---

### Step 4.2 — Verify per-slice flip distribution table

Action: Press T to navigate to the "Per-Slice Flip Distribution" table.

Expected result: Column headers "Slice", "PASS→FAIL", "FAIL→PASS" are announced
before each data cell (scope="col"). Each data cell is associated with its column
header. PASS→FAIL and FAIL→PASS are distinguished by text label — not color alone.

Pass / Fail: ___

---

### Step 4.3 — Verify case-list table structure

Action: Press T to navigate to the "Case List" table.

Expected result: Column headers ("Case", "Slice", "Old Verdict", "New Verdict",
"Old Reasoning", "New Reasoning") are announced before each data cell. Old and new
verdicts ("PASS", "FAIL") are announced as text. Reasoning is readable. No cell
is announced with only a color or CSS class.

Pass / Fail: ___

---

## Page 5 — SME Label Form (`/label/{token}`)

### Step 5.1 — Navigate to the Label Form and verify rubric side panel

Action: Navigate to the label form URL using a signed capability link (token
provided by the system). Press D (or landmark shortcut) to navigate to the
"Rubric" aside landmark.

Expected result: The screen reader announces "Rubric, complementary" (or
"Rubric, region") with the label text "Rubric" from the `aria-labelledby`. The
rubric contains dimension anchors (e.g. "Quality", "Relevance") with links to
rubric definitions. The rubric is announced as a distinct region, separate from
the main labeling area.

Pass / Fail: ___

---

### Step 5.2 — Navigate the labeling progress indicator

Action: Navigate to the `<main>` region. Find the progress indicator element.

Expected result: The screen reader announces the progress as a "progressbar" role
with label "Items to label" and the current item count (e.g. "Items to label: 2").

Pass / Fail: ___

---

### Step 5.3 — Navigate label items and verify fieldset/legend structure

Action: Tab through the label items. Each item is wrapped in a `<fieldset>`.

Expected result: The screen reader announces each item group via its `<legend>`
text (e.g. "Item: item-1"). Within each item:
  - Dimension labels ("quality", "relevance") are announced before the
    corresponding `<select>` element (associated via `<label for=>`).
  - Select options ("(select)", "PASS", "FAIL") are announced when the select
    receives focus.
  - The "Reason / notes" textarea is labeled "Reason / notes".
  - The "Skip / flag for review" checkbox is wrapped in a `<label>`.

Pass / Fail: ___

---

### Step 5.4 — §10 Receipt-Ritualization Check (label form context)

Action: Navigate to the form's submit area.

Expected result:
  (a) The "Submit Labels" button is announced with its label text.
  (b) The button is reachable via Tab.
  (c) The form uses `method="post"` and the submit action is `/label/{token}/submit`
      — verifiable from the announce or page source. There is no auto-submit.
  (d) After submission, the server enforces append-only labeling (confirmed by
      the system, not visually). A re-submission attempt should result in a server
      rejection or new-round prompt.

Expected result: Submission is an explicit, deliberate action requiring the annotator
to actively select labels and press submit. The form does not auto-advance on a
single option select.

Pass / Fail (a): ___ Pass / Fail (b): ___ Pass / Fail (c): ___ Pass / Fail (d): ___

---

## Async Completion Announcements — Summary Check

This section consolidates the async announcement check across all pages.

### Step 6 — Verify aria-live=polite region

Action: On any page that supports live status updates (Run Report while running,
or Inbox when a new approval arrives), wait for or trigger an async event.

Expected result: The screen reader politely announces the event message in the status
region (role="status", aria-live="polite") without moving focus. Events to test:
  - "run_complete" — announces run completion
  - "approval_arrived" — announces a new inbox item
  - "guard_met" — announces a guard condition met

Focus does NOT move to the live region. The announcement interrupts speech only when
the current speech finishes (polite, not assertive).

Pass / Fail: ___

---

## Pass / Fail Checklist — DoD 7

Record YES or NO for each item. All must be YES for the UAT gate to pass.

| # | Check | Page | Result |
|---|-------|------|--------|
| 1 | Inbox landmarks announced (nav + main + items region) | Inbox | |
| 2 | Inbox item status ("pending") announced as text, not color only | Inbox | |
| 3 | Guard status ("Met"/"Unmet") announced as text, not color only | Overview | |
| 4 | Guard table column headers announced before data cells (scope) | Overview | |
| 5 | Lifecycle diagram is aria-hidden; text alternative is announced | Overview | |
| 6 | Verdict stamp ("PASS"/"FAIL") announced as text in verdict section | Run Report | |
| 7 | Regression delta (▼ + numeric value) announced without color | Run Report | |
| 8 | Diff add lines announced with "+" prefix or <ins> semantic | Run Report | |
| 9 | Diff del lines announced with "-" prefix or <del> semantic | Run Report | |
| 10 | Aggregate row is collapsed at end; labeled "navigation only" | Run Report | |
| 11 | Async run-complete announcement is polite (focus does not move) | Run Report | |
| 12 | Direction split ("PASS→FAIL", "FAIL→PASS") announced as text | Replay | |
| 13 | Flip distribution table headers announced with scope | Replay | |
| 14 | Rubric aside announced as distinct "complementary" landmark | Label Form | |
| 15 | Item fieldset+legend announces item grouping | Label Form | |
| 16 | Select labels ("quality", "relevance") announced before select | Label Form | |
| 17 | "Submit Labels" button announced with label text | Label Form | |
| 18 | aria-live=polite region announces events without moving focus | All pages | |

**UAT verdict (U7):** With a screen reader, are diff add/del, PASS/FAIL verdicts,
guard status, and async-completion announcements all perceivable without relying
on color?

**YES** / **NO** (circle one)

Tester: ___________________________ Date: ___________ Screen reader: ___________

---

## Notes

- The four governance pages are: Approval Inbox, Standard Overview, Run Report,
  Replay Report. The label form is the fifth item.
- If a step fails on "color alone" (the information is only conveyed by CSS color
  with no text or non-color icon signal), it is a DoD 7 blocking failure (R25 §8.7).
- Screen reader announcements vary by AT and browser combination. If the information
  IS present in the DOM (text node, aria-label, scope attr) but not announced,
  first confirm your AT + browser combination. Re-test with a second AT before
  recording as a failure.
- async-completion announcements (Step 6) require a live system; if the test
  environment does not have a running eval job, use `litmus seed run-complete-event`
  to fire a synthetic event.
- This drill covers U7. The keyboard-only approval walkthrough is DoD 6 / U6:
  see docs/acceptance/dod6-keyboard-drill.md.
