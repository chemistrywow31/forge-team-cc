# notes-lens-ui — L2 UI 介面（互動設計 + 視覺系統)診斷

> Attribution: authored by u-team Interaction Designer + Visual Design System Designer combined lens
> (general-purpose subagent, model sonnet, agentId a4e83fb31e5a08ca2), dispatched by conductor
> 2026-07-09, change cddn-ux-optimization phase-1-discover. Persisted verbatim by conductor per
> dispatch-hygiene.md. Inputs: interaction-designer + visual-design-system-designer charters,
> screen-state-operability + visual-system-tokenization skills (u-team), notes-audit-charter.md,
> codebase-map-cddn.md, cddn frontend source (incl. messages/zh-Hant.json).

## STATUS

DONE_WITH_CONCERNS

## CONCLUSIONS

### 【KU-2 解析】ASR 側欄轉錄與 Canvas 的視覺關係

`workbench-shell.tsx:194–250` 確認三欄並排結構：左欄（Canvas/數理/五行）— 中欄（Note Blocks）— 右欄（SidePanel，寬 `lg:w-72`）。ASR（`RecordingPanel` + `TranscriptDisplay`）在 SidePanel 右欄最上方。Desktop：三欄同時可見，z-order 扁平（無 overlay），使用者需眼球左右移動才能對照轉錄文字與棋盤。行動裝置：單頁 tab 切換（canvas / notes / sidepanel），ASR 與 Canvas 完全不能同螢幕呈現。**視覺空間感零整合**——ASR 轉錄與棋盤的對照關係完全靠使用者記憶。

### 【KU-4 解析】divination-term TipTap Extension 狀態

Extension 完整實作於 `features/notes/extensions/divination-term.ts`，正式掛入 `use-editor.ts:73`。標記樣式為 `mark[data-divination-term]`，tooltip 靠 HTML `title` 屬性（`renderHTML` 中 `title: attributes.definition`）。**但**：`setDivinationTerm` 指令未從任何 UI 元素呼叫（`grep setDivinationTerm` 全專案僅找到定義與型別宣告）；`rich-text-editor.tsx` 工具列不含 DivinationTerm 按鈕；config-items 資料**未**做為 tooltip definition 來源使用。**結論：Extension 已實作但 UI 入口完全缺失，功能對使用者不可見。**

### 嚴重性發現表（依嚴重性排序）

| # | 畫面 | 情境 | 嚴重性 | 證據 | 使用者影響 | 建議 |
|---|------|------|--------|------|-----------|------|
| F-01 | Workbench 版本時間軸 | S-4 | CRITICAL | `version-timeline.tsx:35,41,84`：「Version History」「No versions yet.」「Restore this version」三行硬編碼英文 | 主要使用者為中文使用者，版本還原核心操作完全英文 | 統一使用 `useTranslations('versions')` 取代硬編碼文字 |
| F-02 | Workbench SidePanel | S-4 | CRITICAL | `side-panel.tsx:282`：`// { id: 'versions', label: t('versions') },` — 版本頁籤被註解掉 | 版本歷史功能在 Workbench 完全不可見，使用者無法訪問 | 恢復版本頁籤，並補上 `ConfirmDialog` 確認還原破壞性操作 |
| F-03 | Dashboard | S-2 | HIGH | `dashboard-view.tsx:151–157`：刪除後無 undo 入口；`confirmDeleteNote` copy「此操作無法復原」——但 API 有 `POST /notes/:id/restore`，trash 機制存在（`use-notes.ts` 有 `restoreNote`）卻無回收站 UI | 使用者誤刪後無法自助還原，增加 Master 支援成本 | 刪除後顯示 toast 含「還原」按鈕（呼叫 `restoreNote`），或新增回收站分頁 |
| F-04 | Workbench 版本還原 | S-4 | HIGH | `version-timeline.tsx:79–86`：點擊「Restore this version」立即觸發 `onRestoreVersion`，無 ConfirmDialog | 誤觸還原無法取消，且當前未儲存的變更會消失 | 加入 `ConfirmDialog` variant="danger"，告知「將覆蓋目前未儲存的變更」 |
| F-05 | Workbench Header | S-1 | HIGH | `workbench-header.tsx:90–91`：筆記類型徽章使用硬編碼 `bg-blue-500/15 text-blue-400 ring-1 ring-blue-500/30` / `bg-amber-500/15...`；`client-notes-tab.tsx:126–127` 同樣 pattern；token 系統未涵蓋「note-type」語義色 | 深色/Mystic 主題下 blue-400/amber-400 不受 theme 控制，對比度無保證 | 在 CSS variables 新增 `--note-type-single-{bg,text,ring}` / `--note-type-destiny-...` |
| F-06 | Settings / Profile | S-6 | HIGH | `profile-settings.tsx:16,212,385,425,466,518,560,568`：role badge、錯誤訊息全用 `bg-red-100 text-red-700`、`text-red-600`、`text-red-500`，繞過 token 系統 | dark/mystic theme 下 `bg-red-100 text-red-700` 組合嚴重失色（淺色背景 + 深色文字在深色主題不可見） | 統一用 `var(--danger)` / `var(--danger-muted)` / `var(--text-primary)` |
| F-07 | Workbench ASR | S-1 | HIGH | `recording-panel.tsx:168`：`recordingState` 顯示為 `<span>{recordingState}</span>`，呈現原始 enum 字串 `'idle'`、`'waiting_auth'`、`'paused'` 給使用者 | 非中文技術字串暴露 | 改為 `t('recordingState.' + recordingState)` 或 switch → i18n key |
| F-08 | DivinationTerm | S-3 | HIGH | `divination-term.ts` 實作完整但工具列無按鈕；`grep setDivinationTerm` 全專案無 UI 呼叫點 | 術語標記功能完全不可用（死功能） | 在 RichTextEditor 工具列加入「術語」按鈕，輸入框取得 definition，呼叫 `setDivinationTerm` |
| F-09 | 全站 | S-1–S-8 | MEDIUM | `globals.css:361–365`：`input:focus / textarea:focus` 覆蓋瀏覽器預設 outline（`outline: none`），未補充等效 focus ring；Button 元件 `focus:ring-2 focus:ring-[var(--accent)]` 有補但 `box-shadow` 方案 | 鍵盤使用者在輸入欄位 focus 時視覺不明確（僅 accent border + box-shadow，部分高對比情境不足）| 確認 Input 元件 focus 視覺符合 WCAG 2.4.11（3:1 contrast on focus indicator） |
| F-10 | Workbench Unlink Client | S-5 | MEDIUM | `workbench-layout.tsx:266–275`：`handleUnlinkClient` catch block 僅寫「Surface-level errors are reflected via stale state; user can retry」但無任何 UI 錯誤回饋 | 解除個案關聯失敗，使用者看到的是靜默無反應 | 加入 inline error state 並顯示「解除失敗，請重試」 |
| F-11 | Workbench Save | S-1 | MEDIUM | `workbench-header.tsx:146`：save status 在 mobile 藏於三點選單（overflow menu）內；桌面有 inline text 顯示 | 行動裝置使用者無從知道儲存狀態（saved/unsaved/error）| 在 mobile header 保留 save status dot 指示器（與 save 按鈕旁邊） |
| F-12 | Share Viewer | S-7 | MEDIUM | `sharing.ts:463–468`：`linkNotFoundTitle`、`linkGoneTitle`、`loadErrorTitle` 有 zh-Hant copy；但 `share-link-list.tsx:127`、`student-share-list.tsx:169`：撤銷按鈕用 `hover:text-red-500`（ad-hoc）；且分享入口在工具面板最深層（Sharing tab → SharePanel → ShareLinkList），入口可發現性差 | 分享操作在 Workbench 三層深，無明顯 primary CTA | 將「建立分享連結」提升為 side panel 頂層 secondary button |
| F-13 | RichTextEditor Toolbar | S-1 | LOW | `rich-text-editor.tsx:73–149`：工具列按鈕 title 屬性全為英文（「Bold」「Italic」「Bullet list」「Text color」「Clear」等） | 純鍵盤或 screen reader 使用者拿到英文 tooltip | 改用 `t('notes.bold')` 等 i18n keys（keys 已存在於 zh-Hant.json） |
| F-14 | Dashboard Empty | S-2 | LOW | `dashboard-view.tsx:153`：`noNotes` copy 為「尚無命盤。」後接 createFirst CTA，但空白態無說明圖示/插畫 | 缺乏視覺引導，新用戶第一次看到空白頁不夠友善 | 加入小型圖示或 onboarding 說明（非阻塞建議） |

### 表現良好（WORKS WELL）

1. **Token 系統主幹扎實**：`globals.css` 定義三主題 (`light / dark / mystic`) 的完整 CSS custom property 體系，Button/Modal/Spinner 等基礎元件全部依賴 `var(--*)`，主題切換零缺漏。（`globals.css:9–118`）
2. **確認對話框模式一致**：`ConfirmDialog` + `variant="danger"` 在刪除筆記、刪除卡片、解除客戶連結等操作均已套用，且 copy 具體（`zh-Hant.json` dashboard、clients 命名空間均有完整說明文字）。
3. **儲存狀態四態完整**：`use-workbench.ts` 定義 `SaveStatus: 'saved' | 'unsaved' | 'saving' | 'error'`，Header 以對應顏色 token (`--success` / `--warning` / `--text-muted` / `--danger`) 顯示；auto-save 按 `autoSaveIntervalMs` 觸發不需手動。（`workbench-header.tsx:31–43`）
4. **ASR 麥克風錯誤有明確 copy**：`zh-Hant.json asr.micError` = 「無法存取麥克風，請確認瀏覽器權限設定。」具操作指引（`recording-panel.tsx:82–87`）。
5. **Input 元件 label 綁定正確**：`input.tsx` 自動從 `label` prop 生成 `htmlFor`/`id` 對，`error` prop 有 `role="alert"` 的輔助 `<p>`，基礎無障礙語義正確。（`input.tsx:13–40`）

## EVIDENCE

| 發現 | 來源 |
|------|------|
| F-01 英文硬編碼 | `version-timeline.tsx:35,41,84` |
| F-02 版本頁籤被註解 | `side-panel.tsx:282` |
| F-03 無 undo/回收站 UI | `dashboard-view.tsx:151–157`；`use-notes.ts restoreNote` 存在但未曝出 |
| F-04 版本還原無確認 | `version-timeline.tsx:79–86` |
| F-05 type badge 硬編碼色 | `workbench-header.tsx:90–91`；`client-notes-tab.tsx:126–127` |
| F-06 Settings error 繞過 token | `profile-settings.tsx:16,212,385,425,466,518,560,568`；`user-management.tsx:15–18,159` |
| F-07 ASR state 暴露 enum | `recording-panel.tsx:168` |
| F-08 DivinationTerm 無 UI 入口 | `divination-term.ts:7`；`rich-text-editor.tsx`（全檔無 setDivinationTerm call）；`grep setDivinationTerm` 結果 |
| F-09 Input focus outline none | `globals.css:362` |
| F-10 Unlink 靜默錯誤 | `workbench-layout.tsx:266–275` |
| F-11 Save status mobile 不可見 | `workbench-header.tsx:146` |
| F-12 分享入口深埋 | `side-panel.tsx:278–285`（tab render 順序） |
| F-13 工具列英文 title | `rich-text-editor.tsx:73–149` |
| F-14 空白態無圖示 | `dashboard-view.tsx:151–157` |

## ARTIFACTS

無（全部返回文字）

## RISKS-UNKNOWNS

1. **KU-3（分享功能完整度）**：`/share/[token]` 路由存在且 ShareLinkList 可建立/撤銷連結，結構骨架可用；但 `sharing.ts:2.6` 標記 MVP 不實作。本審計確認前端 UI 已實作，但 backend E2E（`e2e/sharing` 測試）與路由保護實測狀態未驗證，審計 S-7 時需以 backend 測試結果為準。
2. **DivinationTerm tooltip 瀏覽器支援**：實作靠 HTML `title` attribute（hover tooltip），行動裝置 touch 無 hover，config-items 術語定義對觸控使用者完全不可見。
3. **版本頁籤重新啟用前**：`VersionTimeline` 恢復前需先修 F-01（英文 copy）和 F-04（無確認），否則上線即 CRITICAL。
4. **ad-hoc 色彩碎片**：`profile-settings.tsx`（603 行無測試）是最高風險的 token 違規集中地，深色主題下 `bg-red-100 text-red-700` 實際對比度未驗證。

## NEXT

依嚴重性順序建議修復批次：
- **Batch 1（CRITICAL，阻塞功能）**：F-01 版本頁籤 copy → i18n；F-02 恢復版本頁籤（與 F-04 同批，加確認對話框）。
- **Batch 2（HIGH，品質損壞）**：F-03 回收站 undo toast；F-05 note-type badge token 化；F-06 Settings 色彩 token 化；F-07 ASR state 字串 i18n；F-08 DivinationTerm 工具列 UI 入口。
- **Batch 3（MEDIUM/LOW）**：F-09 focus 對比確認；F-10 Unlink 錯誤回饋；F-11 行動存檔狀態可見；F-12 分享入口提升；F-13 工具列 title i18n；F-14 空白態圖示。

STATUS: DONE_WITH_CONCERNS
