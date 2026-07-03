# Decisions Log (ADR-lite)

Format: `- [D-{yyyymmdd}-{n}] decision | why | alternatives rejected`

- [D-20260704-6] Litmus requirements authored as greenfield `## ADDED` deltas, structural invariants as DB/API MUSTs | no living Litmus spec, spec's own guards are the external oracles that make each MUST testable | informal prose (untestable), MUST without scenario (forbidden)
- [D-20260704-7] Single PostgreSQL doubles as job queue (`FOR UPDATE SKIP LOCKED`) and append-only audit ledger | batch eval + DB-level duty constraint + one-store simplicity (§6.2/§7) | MongoDB, Kafka/RabbitMQ, dedicated vector DB
- [D-20260704-8] Enforcement only at API/DB; CLI first-class, Web same payload | removes CLI/Web defense gap and "seen ≠ recorded" second truth source | UI-layer guards, full React SPA
- [D-20260704-9] Async progress by polling (5s+backoff), not SSE | DB-queue event source is DB polling anyway (BC3/§7) | SSE, websockets
- [D-20260704-10] Startup + docker scripts as runnable skeletons + task specs; finalized in build | final scripts depend on emerged `litmus/` layout | polished scripts now (fictional layout), no scripts (loses §6.2 deploy shape)
- [D-20260704-11] UAT ordered riskiest-first, DoD 2 hard-block as U1 | the no-override hard block is the system's core reason to exist | DoD-numeric order, coverage-only order
