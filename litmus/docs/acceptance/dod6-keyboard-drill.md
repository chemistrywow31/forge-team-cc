# DoD 6 — Keyboard-Only Approval Walkthrough Drill

**Drill type:** human-executed at the UAT gate. Results are recorded in the UAT gate
log. This script does NOT enter `verified.list`.

**UAT reference:** U6 [R25, DoD 6] — "Complete inbox → view evidence → attestation →
approve/return using only the keyboard. Did the entire flow work with no mouse? YES/NO."

**Requirement:** R25 (WCAG 2.2 AA, WAI-ARIA APG, spec §8.7, DoD 6).

**Related drill:** docs/acceptance/dod7-screenreader-drill.md (UAT U7).

---

## Prerequisites

Before starting this drill, confirm all of the following:

- [ ] The Litmus acceptance environment is running (see `scripts/acceptance-env.sh`).
- [ ] A pending approval item exists in the inbox. If not, seed one:
  `litmus seed synthetic-approval` (creates a draft ChangeSet with evidence).
- [ ] The approval item has at least one blocker-level evidence receipt available.
- [ ] You are logged in as a reviewer account (distinct from the producer account).
- [ ] Your browser is a modern Chromium-based browser or Firefox.
- [ ] Your mouse is physically set aside or unplugged for the duration of the drill.
- [ ] No sticky keys or mouse-keys accessibility feature is active.
- [ ] Browser zoom is at 100% (or 200% if testing high-zoom path; record which).

**Assistive technology:** None required for this drill (keyboard-only, no screen reader).

---

## Walk A — Inbox to Approve

### Step 1 — Navigate to the Approval Inbox

Action: Type the URL `http://localhost:8000/inbox?tab=pending` in the browser
address bar and press Enter.

Expected result: The Approval Inbox page loads. The page title reads
"Approval Inbox". The pending tab is active (marked `aria-current="page"`).
A list of pending approval items is visible.

Pass / Fail: ___

---

### Step 2 — Focus enters the page body

Action: Press Tab once to move focus out of the address bar into the page.

Expected result: Focus lands on the first focusable element in the page body.
This is the first navigation tab link ("pending", "decided", or "audit").
A visible focus ring is displayed around the focused element.

Pass / Fail: ___

---

### Step 3 — Tab through inbox navigation tabs

Action: Press Tab once or twice to cycle through the inbox tab links
("pending", "decided", "audit").

Expected result: Each tab link receives a visible focus ring in turn. No focus
is lost or jumps to an unexpected element. Tab order follows the DOM reading order
(pending → decided → audit).

Pass / Fail: ___

---

### Step 4 — Navigate to a pending approval item

Action: Tab until focus reaches the first inbox item link. The link text is the
subject of the pending ChangeSet (for example "ChangeSet CS-17 approval"). Press
Enter to open the item detail page.

Expected result: The inbox item detail page loads. The URL changes to
`/inbox/{item-id}`. The page title reflects the item subject. Focus lands on the
page heading (h1) via full-page navigation (no partial swap).

Pass / Fail: ___

---

### Step 5 — Review the evidence sidebar (regression summary)

Action: Tab forward through the page. The evidence page shows:
  - A regression summary sidebar (diff of the change, verdict table).
  - Guard-status indicators (Met / Unmet).

Verify that:
  (a) Each evidence section is reachable via Tab without using the mouse.
  (b) Diff lines are marked with "+" (added) and "-" (removed) text prefixes —
      not color alone.
  (c) Verdict cells show "PASS" or "FAIL" text alongside any icon.
  (d) Guard status shows "Met" or "Unmet" text, not color alone.
  (e) Focus moves in a logical reading order through the evidence.

Expected result: All evidence sections are keyboard-reachable. The "Jump to Next
Change" button in the diff component (accesskey Alt+N) is present and can receive
focus.

Pass / Fail (a): ___ Pass / Fail (b): ___ Pass / Fail (c): ___
Pass / Fail (d): ___ Pass / Fail (e): ___

---

### Step 6 — §10 Receipt-Ritualization Check (attestation is content-reviewed)

**This step verifies that approval requires content review, not one-click.**

Action: Scroll the evidence page (using keyboard: Page Down / End) to review all
sections:
  - Direction-split section: PASS→FAIL and FAIL→PASS counts.
  - Per-slice verdict table: slice × dimension verdicts.
  - Guard-checks table: each guard's value, threshold, and status.

Confirm that:
  (a) The approval form is not visible until the evidence page is fully loaded
      (the version_token is issued by the server on GET of this page, proving
      the approver arrived here before submitting).
  (b) The approval form requires an explicit submit action — no auto-submit or
      timer-based submission.
  (c) The submit button is reachable via Tab and clearly labeled ("Approve" or
      "Return").

Expected result: The page requires active navigation through evidence before the
approval form can be submitted. The form is a full-page POST (not an in-place
htmx swap). This is the attestation content-review mechanism (§10
receipt-ritualization): the version_token hidden field proves the reviewer
visited this page.

Pass / Fail (a): ___ Pass / Fail (b): ___ Pass / Fail (c): ___

---

### Step 7 — Tab to the Attestation / Approve Form

Action: Tab forward until focus reaches the approval form area. The form should
contain:
  - A hidden version_token field (set automatically by the server).
  - A submit button labeled "Approve".
  - A separate "Return" button or link.

Expected result: Focus reaches the Approve button and the Return button (or link)
without requiring a mouse. Both controls are visibly focused when active.

Pass / Fail: ___

---

### Step 8 — Activate the Approve action

Action: With focus on the Approve button, press Space or Enter to submit the form.

Expected result:
  (a) The form submits via a full-page POST (the page fully reloads — no partial
      DOM swap). This is the PRG (Post→Redirect→GET) pattern.
  (b) After submission, the browser redirects to a confirmation page or back to
      the inbox.
  (c) Focus lands on the page heading (h1) of the redirected page — not in a
      random or invisible location.
  (d) A status announcement appears (e.g. "Approval submitted successfully").
      If the live region is present, screen readers would announce this;
      keyboard-only users see the page state change.

Pass / Fail (a): ___ Pass / Fail (b): ___ Pass / Fail (c): ___ Pass / Fail (d): ___

---

## Walk B — Return (reject) via keyboard

Repeat Steps 1–7 with a second pending item, then:

### Step 9 — Activate the Return action

Action: Tab to the Return button (or link) on the item detail page. Press Enter
or Space to activate it.

Expected result: The item is returned (rejected) via a full-page POST. The browser
redirects back to the inbox. The item appears in the "decided" tab with status
"returned". Focus lands predictably on the page heading.

Pass / Fail: ___

---

## Pass / Fail Checklist — DoD 6

Record a final YES or NO for each item. All must be YES for the UAT gate to pass.

| # | Check | Result |
|---|-------|--------|
| 1 | Inbox page loads and first focusable element receives focus via Tab | |
| 2 | All inbox tab links (pending/decided/audit) reachable via Tab | |
| 3 | Pending item link is Tab-reachable and activatable via Enter | |
| 4 | Item detail page loads; focus lands on page heading | |
| 5 | All evidence sections reachable via Tab in logical order | |
| 6 | Diff shows "+"/"-" text prefix — not color alone | |
| 7 | Verdict cells show "PASS"/"FAIL" text — not color alone | |
| 8 | Guard status shows "Met"/"Unmet" text — not color alone | |
| 9 | §10: Approval requires active navigation through evidence (version_token) | |
| 10 | Approve button reachable via Tab; activatable via Enter/Space | |
| 11 | Return button reachable via Tab; activatable via Enter/Space | |
| 12 | Approve action uses full-page POST (page fully reloads — no partial swap) | |
| 13 | Focus lands predictably after redirect (page heading) | |
| 14 | Entire flow completed without touching the mouse | |

**UAT verdict (U6):** Did the entire flow (inbox → evidence → attestation → approve/return)
work with no mouse?

**YES** / **NO** (circle one)

Tester: ___________________________ Date: ___________

---

## Notes

- If any step fails, record which step and describe the observed behavior.
- Failures in Steps 6(a)/(b)/(c) indicate a §10 receipt-ritualization gap (attestation
  bypassed without content review) — this is a blocking failure for DoD 6.
- Failures in Step 8(a) (no full-page POST) indicate the PRG constraint (BC3) is broken —
  this is a blocking failure for R25 §8.7.
- Visible focus rings are required; browser default focus styles are acceptable unless
  they fail WCAG 2.4.7 (Focus Visible — any visible focus indicator).
- This drill covers U6. The screen-reader walkthrough is DoD 7 / U7:
  see docs/acceptance/dod7-screenreader-drill.md.
