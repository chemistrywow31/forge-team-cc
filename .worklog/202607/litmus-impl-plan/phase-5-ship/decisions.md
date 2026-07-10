# Decisions — phase-5-ship (living-spec merge-back)

Change: litmus-impl-plan. Phase: 5 (ship-and-learn). Author: spec-analyst.
Each decision traces to findings/references in this phase folder.

## D-20260710-1 — Living spec lives at `.forge/specs/litmus.md` and supersedes the external source
**Decision:** Write the authoritative Litmus spec into this repo at `.forge/specs/litmus.md`; the
external `t-team/litmus-system-spec.md` is NOT edited. A provenance header states the supersession
relationship (source = design origin + rationale via §x.y; living spec = enforceable surface for
future changes here).
**Why:** The dispatch constraint is explicit — the external spec is not ours to edit, yet future
changes in this repo must diff against a single authoritative document (the whole point of
merge-back per forge-write-spec Archive). Placing it under `.forge/specs/` matches the
consistency-check target every future spec-delta reads (spec-delta.md:24-25).
**Alternatives rejected:** (a) edit the t-team source — forbidden, cross-repo and not ours;
(b) leave `.forge/specs/` empty and keep the delta as the reference — future changes would diff
against a delta with `## ADDED` markers and unresolved amendment blocks, not a clean spec, breaking
the single-truth rule. Traces to: references.md (skill Archive section, dispatch constraints).

## D-20260710-2 — Restate requirements inline; drop all delta markers; keep RFC 2119 + G/W/T
**Decision:** The living spec presents R1–R26 as plain requirements (no `## ADDED`/`## MODIFIED`/
`## REMOVED` headers), each retaining its RFC 2119 keyword and ≥1 Given/When/Then scenario. BC1–BC8
kept verbatim; the 3 open questions dropped (all resolved/defaulted at the spec gate per HANDOFF
gate_log — they were gate inputs, not requirements).
**Why:** A living spec is a description of the system as-built, not a diff; delta markers are only
meaningful relative to a prior spec, and here the prior spec was empty (greenfield). Scenarios and
RFC 2119 keywords are the testable surface and must survive. Open questions are decision artifacts,
not behavior.
**Alternatives rejected:** (a) keep delta markers — meaningless with no baseline, misleads the next
change into thinking these are pending deltas; (b) drop scenarios for brevity — violates "no MUST
without a testable scenario" and destroys the oracle linkage. Traces to: references.md (spec-delta
all-ADDED, greenfield), findings.md item 1.

## D-20260710-3 — Fold amendments into the affected requirement text; record provenance in a table
**Decision:** A1 and A5 (behavior changes) and fix2/fix4 are folded directly into R17/R19/R20/R6
requirement text and given their own scenarios; A2/A3/A4 (test-oracle sign-offs, no behavior change)
are recorded in an "Amendment provenance" table with A3's route-visibility strengthening reflected
in R5 scenario 2. Every landing is cited with its git commit + file, verified against git before
being written as applied.
**Why:** Deltas are append-only during build (never rewrite history in the change folder), but the
living spec is exactly where they collapse into the requirement — the merge-back's job. Behavior
amendments must change the requirement text (otherwise the living spec understates enforcement,
e.g. R17 would omit fail-closed). Oracle-only sign-offs must not inflate requirements, so they stay
in the provenance table. Git-verification (esp. A5 sentinel-removal re-checked in
`standard_version_sm.py`) honors the continuation rule "trust git, not the file, on conflict".
**Alternatives rejected:** (a) copy amendment blocks verbatim into the living spec — leaves
`## AMENDED {date}` history markers in a document that is supposed to be the clean current truth;
(b) fold A2/A3/A4 into requirement bodies as if they were behavior — would misrepresent test
strengthening as system behavior. Traces to: references.md (amendments A1–A5, git-truth
verification), findings.md items 2-3.

## D-20260710-4 — Amendment governs delta on conflict; none found here
**Decision:** State the rule (later amendment ruling wins over the original delta item) and record
the finding that no delta↔amendment contradiction exists — A1–A5 tighten or wire the same
requirements without reversing any MUST.
**Why:** Dispatch constraint requires that conflicts resolve to the amendment and be recorded. The
honest finding is that there was no conflict to resolve (all amendments are additive/tightening),
which is itself worth recording so a future reader does not hunt for a silent override.
**Alternatives rejected:** silently assume no conflict — leaves the reader unable to confirm the
merge was faithful. Traces to: findings.md item 4.
