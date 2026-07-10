# references — cddn-ux-optimization / phase-1-discover

每項 findings 條目都可回溯到以下來源之一。

## 使用者指示(user statements)

- R-U1 — Owner 任務簡述(2026-07-09,/forge 指令):對 `/Users/wow/wrk/side_proj/cddn` 做完整優化評估(使用流程、UI 介面、操作體驗、效能),搭配 `../A-Team/teams/u-team` 以 agent team 模式評估,產出執行計劃;計劃產出後同樣以 agent team 派工執行,執行動作依複雜度分派適合的模型。

## 目標專案(cddn)

- R-C1 — `/Users/wow/wrk/side_proj/cddn/CDDN-SPEC.md`(產品規格;§1 願景、§2 功能模組、§2.2 自由標註、§2.6 分享、§12 未來擴充、§14 效能目標)
- R-C2 — `/Users/wow/wrk/side_proj/cddn/README.md`(Usage Guide、部署)
- R-C3 — `/Users/wow/wrk/side_proj/cddn/package.json`(monorepo workspaces 定義)
- R-C4 — cddn 原始碼 @ HEAD `0eaad496`(frontend/backend/shared/nginx/docker;各 lens 引用之 file:line 以此為準)
- R-C5 — `/Users/wow/wrk/side_proj/cddn/CLAUDE.md`(cddn 專案指示,mapper 讀取)

## u-team(方法論來源)

- R-T1 — `/Users/wow/wrk/side_proj/A-Team/teams/u-team/AGENTS.md`(團隊定位、audit 路徑、Universal Norms、Completion Contract)
- R-T2 — `/Users/wow/wrk/side_proj/A-Team/teams/u-team/CLAUDE.md`(Runtime Status:Claude tree 為唯讀鏡像,非可執行 team)
- R-T3 — u-team 角色章程(lens 各自載入):`.claude/agents/strategy/scenario-strategist.md`、`architecture/product-flow-architect.md`、`interaction/interaction-designer.md`、`design/visual-design-system-designer.md`、`review/usability-accessibility-critic.md`、`review/frontend-feasibility-reviewer.md`
- R-T4 — u-team skills(lens 各自載入):`scenario-to-flow-blueprinting`、`screen-state-operability`、`visual-system-tokenization`、`accessibility-and-semantic-web-contract`、`frontend-feasibility-gate` 之 SKILL.md

## Forge 內部產出物(本 phase 生成)

- R-F1 — `.forge/knowledge/codebase-map-cddn.md`(codebase-mapper 產出,210 行)
- R-F2 — `notes-audit-charter.md`(本資料夾;Scenario Strategist lens 產出:persona、S-1..S-8、判準、範圍裁決、KU-1..7)
- R-F3 — `notes-lens-flow.md`(L1 使用流程/IA)
- R-F4 — `notes-lens-ui.md`(L2 UI 介面)
- R-F5 — `notes-lens-usability.md`(L3 操作體驗/a11y)
- R-F6 — `notes-lens-feasibility.md`(L4 前端可行性)
- R-F7 — `notes-lens-perf.md`(L5 效能工程)

## Forge 章程/skill(流程依據)

- R-P1 — forge-team-cc CLAUDE.md(conductor workflow、lanes、gates)
- R-P2 — `.claude/rules/dispatch-hygiene.md`(fresh-context dispatch、findings 落檔程序)
- R-P3 — `.claude/skills/forge-map-codebase/SKILL.md`(mapper 載入)
- R-P4 — `.claude/skills/stack-react-next/SKILL.md`(L5 載入)
- R-P5 — `hooks/path-policy.json` + `hooks/path-policy-check.sh`(跨 repo 寫入權限判定依據)

無其他外部 URL 來源。No established reference found for「cddn 實機執行畫面」(本輪為靜態程式碼審計,未啟動應用 — 見 decisions.md D-3)。
