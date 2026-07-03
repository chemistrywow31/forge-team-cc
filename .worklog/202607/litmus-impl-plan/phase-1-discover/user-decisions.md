# User Decisions — litmus-impl-plan discover interview (2026-07-04)

Source: conductor-level structured interview with the owner (AskUserQuestion), verbatim rulings.
This file is an input source for the phase-1 triad (cite as a user statement in references.md).

## Task brief (owner's words, 2026-07-04)

將 `/Users/wow/wrk/side_proj/t-team/litmus-system-spec.md` 完整規劃、拆解成實作規格。實作規格必須包含:
細部 task、進度管理、開發順序、啟動腳本、docker build 腳本、測試案例、功能文件(包含但不限於)。
目標:讓後續開發團隊可以直接利用這份完整規劃將專案開發到全部完成。
後端 Python;DB 傾向 MongoDB(見裁定 2,已改定 PostgreSQL);前端不限;其餘自行規劃。

## Rulings

1. **path-policy hook fix**: approved. Conductor patched `hooks/path-policy-check.sh` to read the
   official `agent_type` field; absent field maps to `conductor`. Verification matrix 11/11 PASS
   (conductor allowed only .forge/state/** + .worklog/**; per-agent scopes enforced; unknown → deny).
2. **DB = PostgreSQL 16** (spec §7 upheld). Owner initially leaned MongoDB; after evidence
   (queue table FOR UPDATE SKIP LOCKED, DB-level approved_by≠produced_by constraint, JSONB,
   append-only hash chain, paired-stats relational queries; Mongo costs: single-node replica set
   for transactions, aggregation complexity, spec deviation), owner selected PostgreSQL. No spec deviation.
3. **Project location = `litmus/` subdirectory of forge-team-cc repo.** Owner override of the
   conductor's separate-repo recommendation. Planning deliverables stay in `.forge/changes/litmus-impl-plan/`.
4. **Open decisions D-1/D-2/D-4: accept spec §12 defaults.**
   - D-1 internal-first; schema reserves tenant key.
   - D-2 cloud single VM (managed PaaS) + Docker Compose.
   - D-4 email deep-link as the minimum notification channel (deployment precondition honored).
   - D-3 was already ruled in spec v0.2: SSR (FastAPI + Jinja/htmx) + per-page JS island escape hatch.
5. **Backend = Python** (matches spec §7: Python 3.12 + FastAPI + Pydantic). Frontend: owner has no
   constraint → spec D-3 ruling stands (SSR + htmx).

## Micro-task log (conductor, hook fix)

- 2026-07-04: fix(hooks) T0 — agent_type detection repaired, 11/11 verification PASS.
  (Belongs in `.forge/knowledge/wall-clock.md`; conductor's path policy excludes `.forge/knowledge/**`,
  so recorded here — transfer at next retro-analyst dispatch.)
