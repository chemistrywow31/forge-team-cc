# notes-lens-flow — L1 使用流程/IA 診斷

> Attribution: authored by u-team Product Flow Architect lens (general-purpose subagent, model opus,
> agentId ac845eb5fbed6b4e7), dispatched by conductor 2026-07-09, change cddn-ux-optimization
> phase-1-discover. Persisted verbatim by conductor per dispatch-hygiene.md.
> Inputs: product-flow-architect charter + scenario-to-flow-blueprinting skill (u-team),
> notes-audit-charter.md, codebase-map-cddn.md, CDDN-SPEC.md, cddn frontend source.

**STATUS:** DONE_WITH_CONCERNS

**CONCLUSIONS — 使用流程／IA 診斷（cddn web，@0eaad49）**

### A. 導航骨幹（IA 盤點 — 實際存在的結構)
- **三層 route group**：`(auth)` 登入註冊、`(app)` 認證後殼層（sidebar + 行動 bottom-nav）、`(public)/share/[token]` 零登入檢視。`app-shell.tsx` 是唯一導航殼；desktop 側欄 9 項、mobile 底欄取前 4 項。
- **Workbench 是自成一格的子應用**：進入 `/workbench/[id]` 與 `/shared/[id]` 後，app 級導航「整個消失」(`bottom-nav-bar.tsx:105` `hidden`；`app-shell.tsx:208` `hasAppBottomNav`)，僅靠 header 一個返回鍵離開。
- **三區域模型 (S-1)**：`workbench-shell.tsx` desktop 三欄同顯（Canvas / Note blocks / Side panel）；mobile 用底部 tab 切換（canvas/notes/sidepanel）。選棋子時自動切到 canvas tab 並展開棋盤 tray（`:107-113`）——此自動路由做得好。
- **Canvas 內另有左側 sub-tab**：棋盤／生命靈數／後天五行／(destiny)（`LeftPanelTabs`）。Side panel 內又有 tab：ASR／Prompts／Config／Sharing（`side-panel.tsx:278-285`）。**巢狀三層 tab**（區域 tab → canvas sub-tab → side-panel tab）是主要認知負擔來源。

### B. 兩項 KU 從程式碼裁決
- **KU-3 分享 = 完整實作（非骨架）**。`use-share-links.ts`/`use-note-sharing.ts` 有真實 API 呼叫；`/share/[token]` 公開頁重用 `WorkbenchShell readOnly`，含 404/410 錯誤態與過期/撤銷訊息（`share/[token]/page.tsx:24-48,66-72`）。建立/複製/撤銷連結、可見性開關（靈數/五行）皆可用（`share-link-list.tsx`）。
- **KU-7 自由標註 = 資料層完整、繪製與編輯 UI 完全缺席**。canvas-store 有 `annotations` 全套 action + serialize/deserialize + undo/redo（`canvas-store.ts:51-53,220-234,284,298`）；但 `chess-board.tsx:327` 標註層是空的 `<Layer />`，且**無任何繪製工具列**。使用者無法畫、也看不到箭頭/圓圈。屬「後端就緒、前端無入口」。

### C. Findings（依嚴重度）

| # | 情境 | 嚴重度 | 證據 (file:line) | 使用者衝擊 | 建議（一行） |
|---|------|--------|------------------|-----------|-------------|
| F1 | S-4 | **CRITICAL** | `side-panel.tsx:280-281`（Versions tab 被註解掉）；`version-timeline.tsx` 全組件已完成但無人呼叫 | 版本歷史瀏覽/還原在 workbench **完全無入口**；S-4 主任務不可達 | 取消註解 Versions tab，接回 `VersionTimeline` |
| F2 | S-2 | **CRITICAL** | dashboard 無 trash 連結（grep 無 `trash/restore` UI）；後端有 `GET /notes/trash`+`POST /:id/restore`（codebase-map:148） | 軟刪除筆記**無法還原**；「回收站」情境無 UI | 新增 `/dashboard` 回收站入口 → trash 列表 + 還原鍵 |
| F3 | KU-7/S-1 | **HIGH** | `chess-board.tsx:8,327`（空 `<Layer />`）；store 有 annotations 但無工具列 | SPEC §2.2 自由標註無法使用；復盤標記能力缺失 | 加標註工具列 + 在 Layer 2 渲染 store.annotations |
| F4 | S-6 | **HIGH** | `auth-guard.tsx:24` `replace('/auth/login')` 不帶目標；`login-form.tsx:32` 一律 `replace('/dashboard')` | 深連結/書籤（如某 workbench URL）登入後**一律掉回 dashboard**，遺失目標 | AuthGuard 記錄 `redirect` query，登入後導回 |
| F5 | S-1/S-3 | **HIGH** | `side-panel.tsx:185,278-285`（audio/prompts 關閉時 tab 消失，預設 tab 動態改變） | 功能旗標關閉時側欄結構默默改變，教學/肌肉記憶失效；ASR 或 Prompt 情境入口可能整個不見 | tab 停用時顯示 disabled 態或說明，而非消失 |
| F6 | S-1/S-7 | **MEDIUM** | `bottom-nav-bar.tsx:105`；`app-shell.tsx:208`；workbench header 僅一個返回鍵 | 進 workbench 後失去全域導航，只能返回上一頁；跨功能跳轉（→clients/prompts 管理）需先退出 | workbench header 增加最小全域選單或麵包屑 |
| F7 | 全域 | **MEDIUM** | 全 `(app)` 無麵包屑/頁面標題列；`app-shell.tsx` 只有側欄 active 高亮 | 深層頁（client detail、shared viewer）缺方位感，不知身處階層何處 | 加一致的頂部麵包屑/標題列 |
| F8 | S-4 | **MEDIUM** | `version-timeline.tsx:82` restore 直接呼叫、無確認框；同檔 `:35,41,84` 硬編英文字串（非 i18n） | 還原為破壞性操作卻無二次確認；且與全站 zh-Hant 不一致 | restore 前加 ConfirmDialog；字串接 next-intl |
| F9 | S-8 | **LOW** | `numerology-test/page.tsx`：純前端、單頁 input→result；但 `app-shell.tsx:169` 入口 `minRole:'master'` | 情境本身流暢；惟一般使用者導航看不到此頁（僅 master），與「計算器」定位有落差 | 確認是否應對非 master 開放，或移除全域入口 |
| F10 | 進入點 | **LOW** | `page.tsx`（`/` 恆顯 marketing）；marketing CTA 全部 `href="/dashboard"`（hero/navbar/cta-footer） | 已登入者落在 `/` 仍看行銷頁；未登入點 CTA 直接被 AuthGuard 彈回 login（而非 register） | `/` 對已登入者導向 dashboard；CTA 對未登入導向 register |

### D. 運作良好之處（WORKS WELL）
1. **建立筆記→直達 workbench 的樂觀路由**：`dashboard-view.tsx:44-52` 選型別 dialog → 建立後 `router.push(/workbench/{id})`，零多餘中繼頁。
2. **選棋子自動聚焦**：`workbench-shell.tsx:107-113` 選件時自動切 canvas tab + 展開 tray，行動端手感佳。
3. **note↔client 雙向連結完整**：workbench `PickClientDialog`（`workbench-layout.tsx:325`）+ client 端 `LinkNoteDialog`/`client-notes-tab.tsx:122` 可直接建立/開啟關聯筆記，S-5 入口可發現。
4. **刪除筆記後智慧返回**：`workbench-layout.tsx:280` 依 `clientId` 決定回 `/clients/[id]` 或 `/dashboard`，符合來源脈絡。
5. **公開分享錯誤態齊備**：`share/[token]/page.tsx` 對 404/410（過期/撤銷）有專屬文案 + 登入連結，零登入摩擦達成。
6. **空白態普遍存在**：dashboard（`:151-158 noNotes+createFirst`）、clients（`:123-125`）、client-notes、share-link-list 皆有空態引導（唯 F2 trash 例外）。

**EVIDENCE**：關鍵行號已列於 Findings 表；補充——`workbench-shell.tsx:131-146`（區域 tab 定義 + mobile 顯隱）、`side-panel.tsx:185`（預設 tab 依 audioEnabled/promptsEnabled 動態決定）、`canvas-store.ts:220-234`（annotation actions 存在）。

**ARTIFACTS**：無（本 dispatch 無法寫檔）。

**RISKS-UNKNOWNS**：
- F1/F2 可能是「刻意暫時隱藏」而非遺漏（F1 註解寫 "hidden for now — re-enable when ready"）；需 PO 確認 S-4 是否列入本輪範圍，否則 CRITICAL 應降級為 known-gap。
- KU-1（行動觸控實機行為）、KU-2（ASR 轉錄與棋子空間關聯）純結構層無法裁決，需截圖／實機，交視覺與互動鏡頭。
- 未驗證 desktop 三欄在窄視窗（1024–1280px）是否擠壓——屬視覺鏡頭，此處不重複。

**NEXT**：將 F1/F2/F4 三項 CRITICAL/HIGH 缺失交 PO 裁決是否納入本輪 spec-delta；F3（KU-7 標註）需與 SPEC §2.2 對照確認優先序；巢狀三層 tab（B 節）之簡化建議交 interaction_designer 於結構凍結後展開。

STATUS: DONE_WITH_CONCERNS
