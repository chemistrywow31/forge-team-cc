# Decisions — litmus-impl-plan / phase-2-specify

Specify-phase decisions. Each traces to phase-2 findings (G-n) + references.

- [D-20260704-6] Author the whole Litmus requirement set as greenfield `## ADDED` deltas, writing structural invariants (duty separation, skip-prevention, no-override, receipt guard, fingerprint invalidation, hash chain) as DB/API-level MUSTs. | Why: no living Litmus spec exists (G-1/references), and the spec's own guards are external oracles that make each MUST testable (G-2). | Rejected: informal requirement prose (no testable scenario, breaks archive merge-back); a MUST without a scenario (forbidden by forge-write-spec).

- [D-20260704-7] Single PostgreSQL store doubles as job queue (`FOR UPDATE SKIP LOCKED`) and append-only audit ledger; no Kafka/vector DB. | Why: batch eval + DB-level duty constraint + one-store simplicity per §6.2/§7 (G-5). | Rejected: Mongo (loses DB constraint + txn simplicity), Kafka/RabbitMQ (over-built for batch), vector DB (embeddings stored in a column).

- [D-20260704-8] Enforcement lives only at API/DB; CLI is first-class and Web consumes the same payload. | Why: removes any CLI/Web defense gap and the "seen ≠ recorded" second-truth-source risk (§8.1/§8.6, G-5). | Rejected: UI-layer guards (bypassable via CLI), full SPA (bus-factor + client-render truth fork, D-3).

- [D-20260704-9] Async progress by polling (5s+backoff, stop at terminal), explicitly not SSE. | Why: under the DB-queue architecture the event source is still DB polling, so SSE adds plumbing not truth (BC3/§7). | Rejected: SSE, websockets (no client-state need).

- [D-20260704-10] Startup + docker scripts ship as runnable skeletons + task specs; final scripts are build tasks. | Why: final scripts depend on the emerged `litmus/` layout; skeleton+spec is reviewable now (phase-1 D-3, G-6). | Rejected: polished scripts now (encode a non-existent layout), no scripts (loses §6.2 deploy shape).

- [D-20260704-11] UAT ordered riskiest-first with DoD 2 (deliberate-degradation hard-block) as U1. | Why: the no-override hard block is the system's core reason to exist; if it fails, nothing else matters (G-3, §9.6). | Rejected: DoD-numeric order (buries the highest-risk check), coverage-only ordering (ignores risk weighting required by the UAT rule).
