# references — cddn-ux-optimization / phase-2-specify

本階段(specify)所有引用來源。每個 findings 條目回溯至此。specify 為綜合階段:不新採外部證據,而是把 phase-1 已凍結的 lens 證據綜合為需求與設計。

## R1 — Phase-1 彙整索引(收斂主題來源)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/findings.md`
- 用途:14 個跨 lens 收斂主題 T1–T14(§1)、KU 裁決表(§2)、lens 發現索引(§3)、WORKS-WELL 保留清單(§4)、5 個待 PO 問題(§5)。此為 spec-delta 需求的組織骨幹(依 D-8)。

## R2 — 審計憲章(personas / 情境 / 成功判準 / 範圍裁決)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-audit-charter.md`
- 用途:P-A/P-B/P-C personas;S-1..S-8 情境與 P1/P2/P3 優先序;每情境四維成功判準表(§三);OUT-of-scope 裁決表(§四)。需求的 target scenario 與驗收標準源出於此。

## R3 — L1 使用流程/IA lens(opus)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-lens-flow.md`
- 用途:F1–F10 file:line 證據;KU-3(分享完整)、KU-7(標註死功能)裁決;WORKS-WELL 6 項。供 T1/T2/T9/T13 引用。

## R4 — L2 UI 介面(互動+視覺,sonnet)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-lens-ui.md`
- 用途:F-01–F-14 file:line;KU-2(ASR↔canvas 零整合)、KU-4(DivinationTerm 死功能)裁決;WORKS-WELL 5 項(token 系統、ConfirmDialog、SaveStatus 四態、micError copy、Input label)。供 T1/T8/T9/T12 引用。

## R5 — L3 操作體驗/a11y lens(opus)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-lens-usability.md`
- 用途:F-1–F-12 file:line;全站 a11y grep 基線(aria-live=0、role=tab=0、skip-link=0);per-widget 鍵盤判定表;WORKS-WELL 5 項(reduced-motion、44px、KeyboardSensor、role=alert、modal 語意骨架)。供 T6/T7 引用。

## R6 — L4 前端可行性 lens(sonnet)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-lens-feasibility.md`
- 用途:F-1–F-10 file:line;整體判定 REVISE;CRITICAL autosave 互蓋(F-1);KU-5(後端 regex)、KU-3、KU-7 裁決;WORKS-WELL 5 項。供 T3/T4/T5/T7/T11 引用。

## R7 — L5 效能工程 lens(sonnet,Forge stack skill)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/notes-lens-perf.md`
- 用途:CRITICAL-1/2 + HIGH-1..5 + MEDIUM-1..3 file:line;EVIDENCE 表;WORKS-WELL 7 項(Konva dynamic import、memo、精確 selector、版本複合 index、jsPDF 動態、nginx immutable cache、Azure SDK 非 bundle)。供 T4/T5/T10/T14 引用。

## R8 — 程式碼地圖 cddn
- 路徑:`.forge/knowledge/codebase-map-cddn.md`
- 用途:HEAD `0eaad496`;精確 verify 指令(type-check/-w、test -w packages/frontend|backend、lint、build);danger zones(profile-settings 603 行、full-board-preview 591、note-block-item 504、workbench-layout 428、versioning.service 318);測試表面(frontend Vitest 38 檔、backend Jest 3 unit + 10 e2e)。供 design.md affected components 與 verify-oracle 策略。

## R9 — CDDN living spec(被優化的產品規格)
- 路徑:`/Users/wow/wrk/side_proj/cddn/CDDN-SPEC.md`
- 用途:§2.1 軟刪除+回收站(明列於 spec 卻無 UI → T2 為規格落差非新功能);§2.2 自由標註(T9 依據);§2.4 版本歷史時間軸(T1 依據);§8 版本重建 <500ms;§9.4 divination-term;§14 效能目標量化值(搜尋 <300ms、載入 <2s、重建 <500ms、canvas <16ms);§2.6 分享標「MVP 不實作」但 KU-3 裁決已完整實作(規格已過時)。此 spec 本輪為 read-only 對照基準,不改寫。

## R10 — Phase-1 決策(繼承的約束)
- 路徑:`.worklog/202607/cddn-ux-optimization/phase-1-discover/decisions.md`
- 用途:D-1 large lane;D-8 收斂主題為組織單位(本階段直接遵循);D-5 模型依複雜度路由(sonnet 盤點型/opus 判斷型)——本階段延伸為需求層 suggested-model 標籤的先例。

## R11 — 撰寫方法 skills
- forge-write-spec:`.claude/skills/forge-write-spec/SKILL.md`(ADDED/MODIFIED/REMOVED + RFC 2119 + Given/When/Then 模板、三維自檢)。
- forge-discover:`.claude/skills/forge-discover/SKILL.md`(scale 分類、open-questions 紀律)。
- u-team delivery-synthesis:`/Users/wow/wrk/side_proj/A-Team/teams/u-team/.claude/skills/delivery-synthesis-and-current-state-diagnosis/SKILL.md`(assessment.md 採其 audit current-state-diagnosis 六欄形狀:Observed friction / Evidence / Likely cause / Affected users+impact / Recommended priority / Dependencies;PASS/REVISE/REJECT 裁決)。
