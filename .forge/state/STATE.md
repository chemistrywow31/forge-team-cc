# Forge State

- **Change**: litmus-impl-plan — Litmus 系統 (v0.2 spec) 完整實作規劃包
- **Lane**: large
- **Phase**: 2 specify — **完成**;⏸ **待 HUMAN GATE (spec)**
- **Gate artifacts**: `.forge/changes/litmus-impl-plan/{spec-delta,design,uat}.md`
- **Worklog**: phase-1、phase-2 三件套均完整
- **已定案**: PostgreSQL 16 · litmus/ 子目錄 · D-1/D-2/D-4 spec 預設 · SSR+htmx · 常駐規則 dispatch-hygiene(全新 agent/任務)
- **Gate 開放問題**: Q1 腳本深度(預設:plan 出骨架+任務規格、build 出成品)· Q2 首條標準內容(預設:合成範例,真實 golden set 待業主域輸入)
- **Legal verbs**: `/gate approve | revise | reject | guide | cloud | abort`
- **Next on approve**: plan 階段 — 全新 task-planner(5 個里程碑計畫)→ 全新 plan-checker(≤3 輪)→ HUMAN GATE (plan)
