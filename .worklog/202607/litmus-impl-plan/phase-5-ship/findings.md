# findings — litmus-impl-plan / phase-5-ship

> Attribution: authored by spec-analyst (subagent, model opus, agentId a5cd6aed5acf7e344),
> dispatched by conductor 2026-07-10, change litmus-impl-plan phase-5-ship (merge-back).
> Harness blocks subagent writes of findings-named files; returned as text and persisted
> verbatim by conductor per dispatch-hygiene.md.

1. **Merge shape is trivial-additive, not a true 3-way merge.** The delta is 100% `## ADDED` against an empty `.forge/specs/` (Glob: only `.gitkeep`; matches spec-delta.md:3). So the living spec = the delta's requirement content restated inline (markers stripped), + BC1–BC8 verbatim, + amendments folded. No MODIFIED/REMOVED reconciliation was needed. Traces to references.md (spec-delta all-ADDED; greenfield verification).

2. **Two amendments change behavior; three are oracle-only.** A1 (end-to-end wiring) and A5 (fail-closed replay guard) alter enforcement and were folded into R17/R19/R20 requirement text with new scenarios. A2/A3/A4 are test-oracle sign-offs (assertions byte-unchanged; only the DB revision / route-walk / tested edge moved) — recorded in the provenance table, not inflated into requirement bodies. A3's broader route visibility is reflected in R5 scenario 2 wording (structural no-batch oracle). Traces to references.md (amendments A1–A5).

3. **Git-truth check on the one condition-bearing amendment (A5) passed.** A5 was a *pre-authorization* with 4 binding conditions; the critical one (sentinel `_REPLAY_ID_UNSET` removed entirely, all sites) was re-verified live in this merge: Grep → no matches; `GuardInputs.replay_report_id: uuid.UUID | None = None` (fail-closed default, line 53); guard raises on `None` (lines 80–85). Confirms fix1_done commit 7f2f9a7 is real. fix2 (canonical hash, bc0df78) and fix4 (R6 DB trigger, 045c86d) recorded from HANDOFF fix records against R20/R6. Traces to references.md (git-truth verification).

4. **No delta↔amendment contradiction.** All amendments tighten or wire the same requirements without reversing any MUST, so the "amendment wins on conflict" rule had nothing to resolve — recorded explicitly so a future reader need not hunt for a silent override.

5. **One residual for the conductor (not blocking this merge):** M5-T02's e2e file `tests/e2e/test_audit_verifier_cli.py` was green but NOT committed (hook blocks implementer from committing `/tests/` files without `.forge/state/.test-edit-approved`) — flagged in HANDOFF M5-T02 `concern`. Living spec R20 is satisfied by committed unit + integration oracles; the uncommitted e2e file is a build-hygiene loose end to close before/at archive, not a spec gap.

Self-check (advisory): completeness PASS (26 reqs + BC1–BC8 + all amendments) · correctness PASS (every MUST ≥1 G/W/T; landings cited) · consistency PASS (greenfield; no contradictions).

STATUS: DONE_WITH_CONCERNS
