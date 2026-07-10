# notes-lens-usability — L3 操作體驗(Usability & Accessibility)稽核

> Attribution: authored by u-team Usability & Accessibility Critic lens (general-purpose subagent,
> model opus, agentId a52b368a048f6deb0), dispatched by conductor 2026-07-09, change
> cddn-ux-optimization phase-1-discover. Persisted verbatim by conductor per dispatch-hygiene.md.
> Inputs: usability-accessibility-critic charter + accessibility-and-semantic-web-contract skill
> (u-team), notes-audit-charter.md, codebase-map-cddn.md, cddn frontend source.

**STATUS:** DONE_WITH_CONCERNS

**CONCLUSIONS — CDDN 操作體驗（Usability & Accessibility）稽核**

審計對象：`cddn/packages/frontend/src`（HEAD `0eaad49`）。維度限定「操作體驗」。全站 `aria-live`=0、`role="tab"`=0、skip-link=0、`sr-only`=2——輔助科技（AT）語意近乎缺席。

### 嚴重度排序 Findings

| # | 情境 | 嚴重度 | 證據 file:line | 受影響族群 | 建議（一行） |
|---|------|--------|---------------|-----------|-------------|
| F-1 | S-1 | **CRITICAL** | `features/canvas/components/chess-board.tsx:296-333`、`piece.tsx:141-208` | keyboard-only / screen-reader | Konva Stage 純滑鼠/觸控；棋子放置、移動、刪除（`onClick`=刪除）皆無鍵盤等價、無 `tabIndex`、無 role/名稱。排盤=核心任務，鍵盤與讀屏使用者 100% 失敗。需提供鍵盤放置模式或表格式替代 UI + off-screen 盤面文字描述。 |
| F-2 | S-1/S-3 | **CRITICAL** | ASR：`recording-panel.tsx`（無 live region）；AI 串流：`chat-panel.tsx:106,139-144`（`Spinner`+`thinking` 無 `aria-live`）；`transcript-display.tsx:51-71`（無 `role="log"`） | screen-reader / all | 語音轉錄字流、AI 回應串流、「思考中」皆為靜默 DOM 更新。讀屏使用者完全不知 AI 已回應或轉錄進行中。轉錄區加 `aria-live="polite"`/`role="log"`，AI 狀態加 `role="status"`。 |
| F-3 | S-2 | **HIGH** | 邏輯存在 `features/dashboard/hooks/use-notes.ts:9,22,48`（`/notes/trash`、`restoreNote`）；但無 trash 路由、`dashboard-view.tsx` 無任何回收站入口 | all users | 軟刪除後**還原功能無 UI 可達**——`restoreNote` 已實作卻無按鈕/頁面觸發。誤刪即不可回復（除非手打 API）。憲章 S-2 判準「還原入口可發現性」直接失敗。需加回收站頁面 + 導覽入口。 |
| F-4 | S-1/S-2/S-3 | **HIGH** | `components/ui/modal.tsx:50-86`（僅 Esc+scroll-lock）；`ConfirmDialog`、`ImportTemplateModal`、`PickClientDialog`、config sheet 全繼承 | keyboard-only / screen-reader | Modal **無 focus trap、無開啟時移焦、無關閉後焦點返回**。Tab 會逸出對話框到背景；關閉後焦點落回 `<body>`。刪除筆記/還原版本/解除客戶連結等破壞性確認框皆受影響。導入 focus-trap + `initialFocus` + restore-focus。 |
| F-5 | S-1/S-2 | **HIGH** | Tabs：`side-panel.tsx:293-308`、`workbench-shell.tsx:285-302`、`dashboard-view.tsx:98-136` 皆 `<button>` 無 `role="tablist"/"tab"`、無 `aria-selected`、無箭頭鍵導覽、無 `tabpanel` 關聯 | screen-reader / keyboard-only | 側欄（ASR/Prompts/Config/Sharing）、工作台（Canvas/Notes/SidePanel）、Dashboard 類型過濾皆為假 tab。讀屏聽到一排無狀態按鈕，不知當前選中項。套用 APG Tabs pattern。 |
| F-6 | S-1 | **HIGH** | `workbench-shell.tsx:199-251`；全站無 skip-link（grep=0）、`<main>` 僅存於 `app-shell.tsx:361`，工作台三欄無 landmark/heading 階層 | screen-reader / keyboard-only | 三區域切換靠視覺 tab；讀屏無 region landmark、無 skip-to-content，須逐一 Tab 穿越側欄棋子與工具列才到筆記區。憲章 S-1「三區域零迷失」對 AT 使用者不成立。每區加 `role="region"`+`aria-label`+ skip-link。 |
| F-7 | S-1 | **MEDIUM** | `side-panel.tsx:311-370`：切 tab 時非當前內容整段卸載（`activeTab === 'asr' &&…`） | all users | ASR 錄音中切到 Prompts tab → `RecordingPanel` 卸載 → `cleanupStream` 停麥。使用者「一邊錄一邊查 Prompt」的合理操作會靜默中斷錄音。改為隱藏而非卸載，或提升錄音狀態至 workbench 層。 |
| F-8 | S-1 | **MEDIUM** | `recording-panel.tsx:167-169`：`{recordingState}` 直接渲染 + `capitalize` | all users（zh 使用者） | 狀態文字直接輸出英文 enum（`recording`/`paused`/`idle`），`capitalize` class 對中文無效，且未走 `next-intl`。命理師（zh-Hant 主要）看到未在地化英文狀態。改用 `t(recordingState)`。 |
| F-9 | S-6 | **MEDIUM** | `login-form.tsx:64-73`、`input.tsx:19,45-49`、`register-form.tsx:138` | screen-reader | 表單 label 綁定靠 `label.toLowerCase()` 派生 id（脆弱，中文 label 會產生無效 id）；錯誤 `<p role="alert">` 未經 `aria-describedby` 關聯到輸入框，且 input 無 `aria-invalid`。憲章 S-6「label 綁定+aria-live」部分達成但綁定不穩。id 改用 `useId()`，錯誤加 `aria-describedby`+`aria-invalid`。 |
| F-10 | S-4 | **MEDIUM** | `version-timeline.tsx:33-92` 全硬編英文（`"Version History"`, `"Restore this version"`, `"No versions yet."`）；且還原按鈕**無確認對話框** | all users / keyboard | 憲章 S-4 判準「版本還原需確認對話框且 focus 正確」——直接 `onRestoreVersion` 無確認，誤點即覆蓋當前內容；文案未在地化。加 ConfirmDialog + `t()`（注意此 tab 目前於 `side-panel.tsx:280` 被註解隱藏）。 |
| F-11 | S-1 | **LOW** | `note-block-list.tsx:413`：`sortingEnabled = !readOnly && !isMobile`；`note-block-item.tsx:277`（`hidden sm:flex`） | keyboard-only（行動） | 桌面鍵盤可拖曳排序（`KeyboardSensor` 已註冊，drag handle 為真 `<button>`+`aria-label`）；但行動版停用 dnd，改用 overflow 選單 move up/down，鍵盤路徑不一致。可接受，記錄之。 |
| F-12 | S-1 | **LOW** | `chess-board.tsx:190-192` 縮放僅 `ctrl/⌘+wheel`；無縮放按鈕（僅 reset）；`piece.tsx:133-139` 單擊即刪除棋子 | low-vision / all | 低視力放大操作隱蔽（無 +/− 按鈕）；單擊刪棋無 undo/確認，易誤刪。加顯式縮放控制 + 刪除確認或 undo。 |

### Per-widget 鍵盤可操作性判定

| Widget | 鍵盤可操作？ | 依據 |
|--------|:---:|------|
| Konva 畫布（放子/移子/刪子） | ❌ 完全不可 | F-1：無 tabIndex/role/鍵盤事件 |
| dnd-kit 筆記區塊排序（桌面） | ✅ 可 | `KeyboardSensor` 註冊 + drag handle 為 `<button aria-label>` |
| dnd-kit（行動） | ⚠️ 替代 | overflow 選單 move up/down |
| Tiptap 工具列 | ✅ 可 | 皆 `<button type="button">`+`title`（F-13 註：`title`≠`aria-label`，讀屏可能只讀符號 B/I） |
| 側欄/工作台/Dashboard tabs | ⚠️ 部分 | 可 Tab+Enter，但非 APG（F-5：無箭頭鍵、無 selected 語意） |
| Modal / ConfirmDialog | ⚠️ 危險 | 可 Esc，但無 trap/焦點返回（F-4） |
| ASR 錄音控制 | ✅ 可 | 真 `<Button>`；但狀態不可聞（F-2/F-8） |
| 版本時間軸 | ✅ 可 | `<button>`；但無還原確認（F-10） |
| 登入/註冊表單 | ✅ 可 | 原生 form + `<Input>`；綁定脆弱（F-9） |

### WORKS WELL（值得保留）

1. **Reduced-motion 實作紮實**：`globals.css:223,322` + marketing 元件 `useReducedMotion()` + SVG `animateTransform` media query（`element-badge.tsx:50`, `five-elements-diagram.tsx:100`）——前庭障礙使用者受保護，優於多數專案。
2. **觸控目標達 44px**：多數互動按鈕帶 `min-h-[44px] min-w-[44px]`（tabs、工具列、reset zoom、drag handle），符合 WCAG 2.2 AA Target Size (2.5.8)。
3. **dnd-kit 已註冊 `KeyboardSensor`**（`note-block-list.tsx:394`）且 drag handle 是帶 `aria-label` 的真 `<button>`——區塊排序桌面端鍵盤可用，是全站少數正確的自訂互動。
4. **表單錯誤用 `role="alert"`**（12 處）+ 登入 `<Input required autoComplete>`——錯誤即時播報基礎已在，補 `aria-describedby` 即達標。
5. **Modal 有 `role="dialog" aria-modal aria-labelledby` + scroll-lock + Esc**（`modal.tsx:53-55`）——語意骨架正確，僅缺 focus 管理。

**EVIDENCE**：所有引用為 `cddn/packages/frontend/src/**`（HEAD `0eaad49`）；全站 grep：`aria-live`=0、`role="tab|tablist|tabpanel"`/`aria-selected`=0、skip-link=0、`sr-only`=2、`role="status|alert"`=12（11 為表單/spinner）。

**ARTIFACTS**：無（純返回文字，READ-ONLY 稽核，未寫檔）。

**RISKS-UNKNOWNS**：
- 未實跑瀏覽器/讀屏/axe，屬靜態 JSX 語意稽核；對比度（contrast）因用 CSS 變數（`var(--text-muted)` 等）未解析實際 hex，無法判定 WCAG 1.4.3——建議另跑工具化色彩稽核（屬「UI」鏡頭範疇）。
- 解決 KU：**KU-2**（ASR↔畫布視覺關聯）與 F-2/F-7 相關——空間關聯對讀屏本就不存在；**部分解 KU-3**：分享/版本 tab 在 `side-panel.tsx:280` 被註解隱藏，S-4/S-7 部分為半成品。
- F-1 若產品定位「桌面滑鼠專用、不宣稱無障礙合規」，CRITICAL 可降級——需 PO 對「是否目標 WCAG 2.2 AA」表態（憲章第五節同一 open question）。

**NEXT**：將 F-1、F-2、F-4、F-5 四項 CRITICAL/HIGH 交 interaction_designer / frontend_feasibility_reviewer 制定無障礙契約（Konva 鍵盤替代、live region、focus-trap、APG Tabs）；F-3（回收站 UI 缺失）交 product_flow_architect 補流程；請 PO 裁決 WCAG 合規目標等級（影響 F-1/F-12 嚴重度）。

STATUS: DONE_WITH_CONCERNS
