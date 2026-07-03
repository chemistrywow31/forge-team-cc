# Findings — litmus-impl-plan / phase-2-specify

(Authored by spec-analyst in dispatch a6dc847a phase-2; persisted by conductor per standing
procedure — the Claude Code harness instructs subagents to return report files as text:
"Subagents should return findings as text, not write report files. Include this content in your
final response instead." Content verbatim.)

## G-1 Coverage (traces F-3/F-4): F1→R7; F2→R2; F3→R8/R9/R10; F4→R11/R12; F5→R13/R14/R15/R16; F6→R17; F7→R18; F8→R19/R20. Invariants: duty-sep→R1, skip-prevent→R2, non_negotiable no-override→R3, dual-sign→R4, receipt guard/422→R5, fingerprint invalidation→R6. §8 interfaces→R21–R25; D-4 notify→R26. Nothing uncovered.

## G-2 External oracle per MUST (EC-3): HTTP 422/409 (R5), DB CHECK/reject (R1), illegal-transition reject (R2/R9), independent SHA-256 verify (R20), κ gate (R8), synthetic-cap reject (R9), contamination flag (R10), bootstrap at n<100 (R14), keyboard/AT walkthrough (R25). No requirement rests on a model self-check.

## G-3 DoD→UAT backbone, riskiest first: U1=DoD2 (deliberate-degradation hard-block), U2=DoD1 (no-bypass approve), U3=DoD5 (audit integrity), U4=DoD3, U5=DoD4, U6/U7=DoD6/7 a11y; U8–U26 per-requirement, one yes/no each <2min.

## G-4 Fixed decisions bound as BC1–BC8 (Postgres16, Python3.12+FastAPI, SSR+htmx/no-SSE, D-1 internal-first, D-2 VM+Compose/no-k8s, D-4 email deep-link precondition, root litmus/, monolith+queue-table) — not reopened; ADR-lite D-6..D-10 records specify choices.

## G-5 Design C4-consistent with §6.2: exact container set, litmus/ tree, DDL surfacing approval CHECK + append-only audit chain + queue table + provenance ENUM + unique fingerprints, §8.6 contract (single-id approve, no batch endpoint), §8.2 CLI, F-3 downstream inventory.

## G-6 Residuals surfaced (not silently defaulted): spec-delta Open-questions carries script-depth + first-standard/ground-truth (with phase-1 defaults) for the spec gate; §11 Q1 ROI out-of-scope. No new material ambiguity.

## G-7 Self-check (advisory, model-judged, NOT the gate): completeness PASS, correctness PASS, consistency PASS (checked `.forge/specs/` empty + source spec, no contradiction).
