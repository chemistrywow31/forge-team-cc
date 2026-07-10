# Spec Delta: cddn-ux-optimization

> 本檔描述對 **既有 cddn 產品** 的優化需求(非新功能設計)。組織單位為 14 個跨 lens 收斂主題(T1–T14),原始 60+ 發現以各 `notes-lens-*.md` 路徑 + 發現 id 保留可回溯性。CDDN-SPEC.md 為 read-only 對照基準,本輪不改寫(落差記於 design.md)。
> 每需求標:`(RFC2119)` 關鍵字 · `id` · 主題 · lens 證據(file:line)· target 情境(S-1..S-8)· 優先(P1/P2/P3)· `complexity {S|M|L}` · `model {haiku|sonnet|opus}`(供 task-planner 路由,最終路由權在 planner)。
> 效能量化驗收依 D-16 標 `[oracle: UAT/manual]`;結構性驗收由 Vitest/Jest 涵蓋。

---

## OPEN QUESTIONS(交 spec gate;附建議預設 + 理由,PO 一裁決即決定 conditional 需求去留)

- **OQ-1 — WCAG 2.2 AA 是否為本產品合規目標?**
  建議預設:**「非畫布互動」採 WCAG 2.2 AA(表單/tab/modal/live-region),Konva 畫布鍵盤替代降級為 v2 known-gap**。理由:表單/modal/tab/live-region 的 a11y 修復是 S~M 級且惠及所有鍵盤與讀屏使用者(R-13/R-14/R-15);Konva 鍵盤放置(R-16)是獨立 L 級大工程,綁進本輪會拖垮里程碑。gate 需求:R-13/R-14/R-15(納入 M4)、R-16(v2)。

- **OQ-2 — 行動裝置是否為正式一等支援目標?**
  建議預設:**桌面為主、行動「可用但非一等」**。理由:responsive 已完整實作(WORKS-WELL-1/13),核心命理師工作流在桌面三欄;行動列為「不回歸」即可,不新增行動專屬優化。gate 需求:R-10(store per-instance 的跨分頁必要性)、R-11 的 mobile save status 子項優先序。

- **OQ-3 — Versions tab 被註解是「未完成即隱藏」還是「暫時停用」?本輪是否恢復?**
  建議預設:**本輪恢復**。理由:後端 versioning API + VersionTimeline 組件皆就緒,缺口僅 tab 接線 + i18n + 確認框;S-4 是 P2 主任務,不補則情境不可達;註解字串 "hidden for now — re-enable when ready" 佐證「就緒即開」。gate 需求:R-01/R-02/R-12(版本時間軸 i18n 子項)。

- **OQ-4 — numerology-test 頁定位?(master-only 入口 vs「計算器」定位矛盾)**
  建議預設:**維持 master-only,僅修正導航一致性(非 master 不顯示入口),不擴大功能**。理由:無 CDDN-SPEC 對應章節(KU-6 未解),定位模糊時最小改動=消矛盾,不投資未確認功能。gate 需求:R-21。

- **OQ-5 — 自由標註(SPEC §2.2)+ DivinationTerm 是否納入本輪補完,或標 v2?**
  建議預設:**標 v2,本輪不補繪製 UI/術語按鈕**。理由:兩者皆「資料層完整、UI 零入口」的死功能,補完是 L 級新建(標註工具列+Layer 2 渲染+互動;術語按鈕+definition 接線),屬「新功能建設」非「修復已審計摩擦」,越 scope-guard。gate 需求:R-16 以外的 T9 全部(標為 v2,不入本輪)。

---

## MODIFIED(改變既有實作的可觀察行為)

### R-01 (MUST) 恢復版本歷史 tab 入口  `[conditional: OQ-3]`
主題 T1 · S-4 · 證據 `side-panel.tsx:280-282`(Versions tab 被註解)、`version-timeline.tsx`(組件完成無人呼叫)(notes-lens-flow F1, notes-lens-ui F-02) · P1 · complexity S · model sonnet · 保留:不破壞 side-panel 既有 tab 顯隱邏輯
系統 MUST 在 Workbench 側欄提供可見且可操作的 Versions tab,接回既有 VersionTimeline 組件。
- Scenario: Given 一則有 ≥1 個歷史版本的筆記在 Workbench 開啟, When 使用者查看側欄 tab 列, Then Versions tab 可見且可點選,點選後顯示該筆記的版本時間軸(而非空白或不存在)。

### R-02 (MUST) 版本還原前二次確認  `[conditional: OQ-3]`
主題 T1 · S-4 · 證據 `version-timeline.tsx:79-86`(還原立即觸發無確認)(notes-lens-ui F-04, notes-lens-usability F-10) · P1 · complexity S · model sonnet · 保留:重用既有 ConfirmDialog variant=danger(WW-2)
系統 MUST 在執行版本還原前彈出確認對話框,明示「將覆蓋目前未儲存的變更」,使用者確認後方執行。
- Scenario: Given 使用者在版本時間軸點擊某歷史版本的「還原」, When 點擊觸發, Then 先出現 danger variant 確認框告知覆蓋風險;僅在使用者按確認後才呼叫還原;按取消則不變更任何狀態。

### R-03 (MUST) 回收站入口與還原 UI  【規格落差補齊,CDDN-SPEC §2.1】
主題 T2 · S-2 · 證據 後端 `GET /notes/trash`+`POST /:id/restore` 齊備、`dashboard-view.tsx` 零入口、`use-notes.ts` 有 restoreNote 未曝(notes-lens-flow F2, notes-lens-usability F-3, notes-lens-feasibility F-9) · P1 · complexity M · model sonnet · 保留:沿用 ApiError.code(WW-12)
系統 MUST 在 Dashboard 提供可發現的回收站入口,列出軟刪除筆記並可還原;刪除筆記後 SHOULD 顯示含「復原」動作的 toast。
- Scenario: Given 使用者已軟刪除一則筆記, When 使用者從 Dashboard 開啟回收站, Then 該筆記出現在回收站列表且有「還原」按鈕,點擊後筆記回到正常列表。
- Scenario: Given 使用者在 Dashboard 剛刪除一則筆記, When 刪除完成, Then 顯示 toast「已移至回收站 · 復原」;點擊「復原」在數秒內呼叫 restoreNote 使筆記復原。

### R-04 (MUST) autosave 多分頁衝突偵測(樂觀鎖)  【CRITICAL 資料安全】
主題 T3 · S-1 · 證據 `use-workbench.ts:167` `findByIdAndUpdate($set,dto)` 無 guard(notes-lens-feasibility F-1) · P1 最高 · complexity M · model opus(跨層契約 + 資料安全判斷) · 保留:擴充 SaveStatus 四態(WW-3)、建於 autosave 快照清空模式之上(WW-14)
後端 PATCH `/notes/:id` MUST 接受 `expectedUpdatedAt` 並在不符時回 409 CONFLICT;前端 SaveStatus MUST 新增 `conflict` 態並提示使用者重新整理,MUST NOT 靜默覆蓋。
- Scenario: Given 同一筆記在兩個分頁開啟,分頁 A 已儲存使更新時間前移, When 分頁 B 以過期的 expectedUpdatedAt 送出 autosave PATCH, Then 後端回 409 CONFLICT,分頁 B 進入 conflict 態並顯示「另一視窗已更新,請重新整理」,且分頁 A 的變更未被覆蓋。
- Scenario: Given 單一分頁正常編輯, When autosave 以最新 expectedUpdatedAt 送出, Then PATCH 成功(200),SaveStatus 回到 saved,既有四態顯示不受影響。

### R-05 (MUST) 搜尋 text index + $text 查詢  【CRITICAL 規模化】
主題 T4 · S-2 · 證據 `notes.service.ts:63` $regex 無 text index、`note.schema.ts` 五 compound index 無 title text(notes-lens-perf CRITICAL-1, notes-lens-feasibility F-5) · P1 · complexity M · model sonnet · `[oracle: 結構=Jest;<300ms 達標=UAT/manual]`
後端筆記搜尋 MUST 使用 MongoDB text index(`title` 建 text index)搭配 `$text` 查詢取代全集合 `$regex` 掃描。
- Scenario: Given `title` 已建 text index, When 後端執行搜尋查詢, Then 查詢使用 `$text` 運算子(可由 explain plan 或 e2e 契約測試驗證命中 index),而非 `$regex` 全掃描。
- Scenario: Given 1000 筆測試資料(UAT 環境), When 使用者搜尋, Then 回應 < 300ms(§14 目標;此項由 UAT 量測,非單元 test)。

### R-06 (SHOULD) Dashboard 搜尋 debounce
主題 T4 · S-2 · 證據 `dashboard-view.tsx:55-58` 無 debounce 每字打 API(notes-lens-feasibility F-6) · P1 速贏 · complexity S · model haiku
Dashboard 搜尋輸入 SHOULD 加 300ms debounce 後再觸發 fetch。
- Scenario: Given 使用者在搜尋框快速連續輸入 5 個字, When 輸入停止, Then 僅在最後一次輸入後約 300ms 觸發一次搜尋請求(而非 5 次)。

### R-07 (SHOULD) Workbench 首載並行化
主題 T5 · S-1 · 證據 `workbench-layout.tsx:168`(note→targetUser 串行)(notes-lens-feasibility F-2) · P2 · complexity M · model sonnet · `[oracle: 結構=Vitest;首字<3s=UAT]`
Workbench 首次載入 SHOULD 將 note / targetUser(divinationProfile)以並行(Promise.all)或後端 embed 方式取得,消除串行瀑布。
- Scenario: Given 使用者開啟 Workbench, When 首載發生, Then note 與 divinationProfile 以並行請求(或單一 embed 回應)取得,而非「note 回來後才發第二請求」的串行鏈(由網路請求時序或程式碼結構驗證)。

### R-08 (SHOULD) config tree 預載/快取 + autosave 與版本 commit 解耦
主題 T5/T14 · S-1 · 證據 `use-config-tree.ts:32`(mount 後 fetch)、`config-items.service.ts:54-66`(3-query)、`use-workbench.ts:112`(autosave 後即 POST version)(notes-lens-perf HIGH-3/HIGH-4/HIGH-5) · P2 · complexity M · model sonnet · `[oracle: 結構=Jest/Vitest;<500ms=UAT]`
config tree SHOULD 於 app 層預載或後端加 TTL 快取;autosave SHOULD NOT 每次都同步觸發版本 commit(改後端事件觸發或前端降頻)。
- Scenario: Given 使用者連續多次 autosave, When autosave 觸發, Then 版本 commit 不與每次 save 一對一耦合(例如每 N 次 save 或後端事件才 commit),PATCH 與版本 POST 不再必然成對串行。
- Scenario: Given 進入 Workbench, When config tree 載入, Then 其請求不阻塞在 note 之後的第三段串行(預載或快取命中,由請求時序驗證)。

### R-09 (MUST) SSE 串流 AbortController + timeout
主題 T11 · S-3 · 證據 `api-stream.ts:44`(fetch 無 signal)、`use-chat.ts:80`(for-await 無 timeout)(notes-lens-feasibility F-3) · P1 速贏 · complexity S · model sonnet · 保留:不破壞 SSE 漸進渲染(WW-11)
AI 串流 MUST 支援 AbortSignal 並設逾時(建議 30s),逾時或中止時進入 error 態顯示可重試訊息,MUST NOT 永久鎖住 UI。
- Scenario: Given Prompt 執行中且後端串流掛住不回, When 達逾時(約 30s), Then abort 觸發,UI 進入 error 態顯示「回應逾時,請重試」,sending 狀態解除(而非永久 spinner)。
- Scenario: Given 串流正常回應, When chunk 陸續到達, Then 既有漸進渲染(placeholder→append→done 替換)行為不變。

### R-10 (SHOULD) ASR store 改 per-instance  `[conditional: OQ-2]`
主題 T7 · S-1 · 證據 `use-transcription.ts:26` module-level singleton(notes-lens-feasibility F-7) · complexity M · model sonnet · 優先序繫於 OQ-2
ASR transcription store SHOULD 改為 per-instance(useRef+useState 或以 noteId 為 key 的 Map),避免多 Workbench 分頁共享狀態互相洩漏。
- Scenario: Given 兩個 Workbench 分頁各開不同筆記並各自錄音, When A 分頁轉錄產生字幕, Then B 分頁的轉錄顯示不受 A 影響(字幕不洩漏、connectionState 不混亂)。

### R-11 (SHOULD) ASR 切 tab 不中斷錄音 + 錄音狀態行動可見
主題 T7 · S-1 · 證據 `side-panel.tsx:311-370`(切 tab 卸載 RecordingPanel)、`workbench-header.tsx:146`(mobile save status 藏 overflow)(notes-lens-usability F-7, notes-lens-ui F-11) · P2 · complexity M · model sonnet
錄音進行中切換側欄 tab SHOULD NOT 卸載 RecordingPanel 而中斷錄音(改為隱藏而非卸載,或提升錄音狀態至 workbench 層);行動裝置 save status SHOULD 保留可見指示器。
- Scenario: Given 使用者正在錄音, When 切換到 Prompts tab 再切回 ASR tab, Then 錄音持續未中斷,轉錄未遺失(而非靜默停麥)。

### R-12 (MUST) 使用者可見英文碎片全面 i18n 化  `[部分 conditional: OQ-3 的時間軸子項]`
主題 T1/T7/T12(彙整同根因) · S-1/S-3/S-4 · 證據 `version-timeline.tsx:35,41,84`、`recording-panel.tsx:167-169`、`rich-text-editor.tsx:73-149`(notes-lens-ui F-01/F-07/F-13, notes-lens-usability F-8) · P1 速贏 · complexity S · model haiku · 保留:多數 key 已存在 zh-Hant.json,不新增顯示邏輯
所有使用者可見的硬編英文字串 MUST 改走 next-intl:版本時間軸文案、ASR recordingState 顯示、Tiptap 工具列 title。
- Scenario: Given 語系為 zh-Hant, When 使用者查看版本時間軸 / ASR 狀態 / 工具列 tooltip, Then 顯示對應中文文案(而非 "Version History"、"idle"、"Bold" 等英文;由 render 快照或 i18n key 對照驗證)。

### R-13 (MUST) 表單 a11y 補強  `[conditional: OQ-1]`
主題 T6 · S-6 · 證據 `login-form.tsx:64-73`、`input.tsx:19,45-49`(label 靠 toLowerCase 派生 id、錯誤未關聯)(notes-lens-usability F-9) · P2 · complexity S · model sonnet · 保留:不移除既有 role=alert(WW-17)
表單輸入 MUST 使用穩定 id(useId),錯誤訊息 MUST 以 `aria-describedby` 關聯輸入框並加 `aria-invalid`。
- Scenario: Given 一個中文 label 的表單欄位驗證失敗, When 錯誤顯示, Then 輸入框有正確 aria-describedby 指向錯誤訊息、aria-invalid=true,且 id 非由 label.toLowerCase 脆弱派生(讀屏可正確關聯)。

### R-14 (MUST) Modal focus 管理  `[conditional: OQ-1]`
主題 T6 · S-1/S-2 · 證據 `modal.tsx:50-86`(僅 Esc+scroll-lock,無 focus trap)(notes-lens-usability F-4) · P2 · complexity M · model sonnet · 保留:既有 modal 語意骨架 role=dialog/aria-modal/aria-labelledby(WW-16)
Modal MUST 在開啟時移焦至對話框、trap focus(Tab 不逸出)、關閉後將焦點還原至觸發元素。
- Scenario: Given 一個 danger 確認框開啟, When 使用者按 Tab 循環, Then 焦點停留在對話框內元素不逸出背景;按 Esc 或確認關閉後,焦點回到原觸發按鈕。

### R-15 (SHOULD) Tabs 套用 APG 語意 + live-region  `[conditional: OQ-1]`
主題 T6 · S-1/S-2 · 證據 `side-panel.tsx:293-308`、`workbench-shell.tsx:285-302`、`dashboard-view.tsx:98-136`(假 tab);`transcript-display.tsx:51-71`(無 role=log)、`chat-panel.tsx:106,139-144`(串流無 aria-live)(notes-lens-usability F-5/F-2) · P2 · complexity M · model sonnet · 保留:不破壞既有 dnd KeyboardSensor 路徑(WW-10)
側欄/工作台/Dashboard tabs SHOULD 套用 WCAG APG Tabs pattern(role=tablist/tab/tabpanel、aria-selected、箭頭鍵導覽);ASR 轉錄區 SHOULD 加 `aria-live=polite`/`role=log`,AI 串流狀態加 `role=status`。
- Scenario: Given 讀屏使用者聚焦側欄 tab 列, When 用箭頭鍵移動, Then 讀屏播報當前選中 tab(aria-selected),tab 與其 panel 正確關聯。
- Scenario: Given 讀屏使用者且 ASR 轉錄進行中, When 新轉錄文字到達, Then live region 播報更新(使用者知道轉錄在進行)。

### R-17 (MUST) nginx 啟用 gzip 壓縮  【單行速贏】
主題 T10 · 全域 · 證據 `nginx.conf`(全文無 gzip,>3MB 未壓縮 JS)(notes-lens-perf HIGH-1) · P1 速贏 · complexity S · model haiku · 保留:不動 `/_next/static/` immutable cache(WW-7)
nginx MUST 對文字類回應啟用 gzip(或 brotli):`gzip on; gzip_types text/html application/javascript application/json text/css; gzip_min_length 256; gzip_vary on;`。
- Scenario: Given nginx 已設 gzip, When 客戶端以 `Accept-Encoding: gzip` 請求 JS/CSS/JSON, Then 回應含 `Content-Encoding: gzip`(由 curl -I 或 e2e 驗證)。

### R-18 (SHOULD) body 字體預載 + docker 資源限制
主題 T10 · 全域 · 證據 `app/layout.tsx:17-27`(Noto preload:false)、`docker-compose.prod.yml`(無 limits)(notes-lens-perf MEDIUM-3/MEDIUM-2) · P2/P3 · complexity S · model haiku
`Noto_Sans_TC`(body)SHOULD 改 `preload:true`(標題用 Serif 維持 false);prod docker SHOULD 設 `deploy.resources.limits.memory`,backend SHOULD 設 Mongoose `maxPoolSize`。
- Scenario: Given layout 設定, When 頁面載入, Then body 字體標記為 preload(document head 出現對應 preload link)。

### R-20 (MUST) 登入後導回原目標 URL + feature-flag tab 顯 disabled 態
主題 T13 · S-6/S-1 · 證據 `auth-guard.tsx:24`/`login-form.tsx:32`(不帶目標一律回 dashboard)、`side-panel.tsx:185,278-285`(flag 關則 tab 消失)(notes-lens-flow F4/F5) · P2 · complexity S · model sonnet
AuthGuard MUST 記錄原目標 URL(redirect query),登入成功後導回該目標而非一律 dashboard;feature flag 關閉的側欄 tab SHOULD 顯示 disabled 態或說明,而非靜默消失。
- Scenario: Given 未登入使用者開啟某 `/workbench/{id}` 深連結, When 被導向登入並成功登入, Then 導回該 workbench URL(而非 dashboard)。
- Scenario: Given 某功能 flag 關閉, When 使用者查看側欄 tab, Then 該 tab 顯示為 disabled 或帶說明(而非整個消失致結構默默改變)。

### R-21 (SHOULD) numerology 導航一致性  `[conditional: OQ-4]`
主題 -(KU-6) · S-8 · 證據 `numerology-test/page.tsx` 純前端單頁、`app-shell.tsx:169` 入口 minRole=master(notes-lens-flow F9) · P3 · complexity S · model haiku
numerology-test 入口 SHOULD 與其 master-only 存取一致(非 master 使用者不顯示全域入口),消除「計算器」定位矛盾;不擴大功能。
- Scenario: Given 非 master 使用者, When 查看全域導航, Then 不出現 numerology-test 入口(避免點擊後無權限的矛盾);master 使用者仍可見。

## ADDED(新增可觀察行為)

### R-11b 已併入 R-11(ASR tab 群);R-08b 已併入 R-08(版本解耦);R-02b 已併入 R-20(導航群)。無獨立 ADDED 條目——本輪全部需求皆為對既有實作的 MODIFIED(優化既有產品的本質)。

### R-08 token 語義色補充(T8)以 MODIFIED 呈現於下(補列)

### R-16 (MAY) Konva 畫布鍵盤替代  `[conditional: OQ-1 → 建議 v2]`
主題 T6 · S-1 · 證據 `chess-board.tsx:296-333`、`piece.tsx:141-208`(Konva 無 tabIndex/role/鍵盤事件)(notes-lens-usability F-1) · v2 · complexity L · model opus · 建議 v2
若 OQ-1 裁決要求畫布完全 a11y 合規,系統 MAY 提供鍵盤放置模式或表格式替代 UI + off-screen 盤面文字描述。**建議標 v2 known-gap**,不入本輪(L 級大工程,越 scope-guard)。
- Scenario(v2): Given 鍵盤-only 使用者, When 以鍵盤放置/移動棋子, Then 有等效鍵盤操作路徑並有讀屏可讀的盤面狀態描述。

## MODIFIED(補列)

### R-19 (SHOULD) note-type / settings 硬編色改語義 token
主題 T8 · S-1/S-6 · 證據 `workbench-header.tsx:90-91`(bg-blue-500/15)、`profile-settings.tsx:16,212,385...`(bg-red-100 text-red-700)(notes-lens-ui F-05/F-06) · P2 · complexity M · model sonnet · 保留:只新增語義 token,不動三主題 token 主幹(WW-1)
note-type 徽章與 settings 錯誤色 SHOULD 改用 CSS 變數語義 token(新增 `--note-type-*` / 沿用 `--danger` 系列),使 dark/mystic 主題下對比度受控。
- Scenario: Given 切換至 dark 或 mystic 主題, When 檢視 note-type 徽章與 settings 錯誤訊息, Then 顏色來自主題 token 且可讀(而非固定 bg-blue-500/bg-red-100 在深色下失色);既有三主題 token 主幹不變。

## REMOVED

無。本輪為優化,不移除既有需求或功能。CDDN-SPEC §2.6「分享 MVP 不實作」的過時描述屬 cddn 團隊 spec 維護,非本輪 REMOVED(記為 design.md 建議)。

---

## 需求→主題→情境涵蓋核對(completeness)

| 需求 | 主題 | 情境 | 優先 | complexity | model |
|------|------|------|------|-----------|-------|
| R-01 恢復版本 tab | T1 | S-4 | P1 | S | sonnet |
| R-02 還原確認框 | T1 | S-4 | P1 | S | sonnet |
| R-03 回收站 UI | T2 | S-2 | P1 | M | sonnet |
| R-04 autosave 樂觀鎖 | T3 | S-1 | P1★ | M | opus |
| R-05 搜尋 text index | T4 | S-2 | P1 | M | sonnet |
| R-06 搜尋 debounce | T4 | S-2 | P1 | S | haiku |
| R-07 首載並行 | T5 | S-1 | P2 | M | sonnet |
| R-08 configTree/版本解耦 | T5/T14 | S-1 | P2 | M | sonnet |
| R-09 SSE abort | T11 | S-3 | P1 | S | sonnet |
| R-10 ASR store per-inst | T7 | S-1 | cond OQ-2 | M | sonnet |
| R-11 ASR tab/mobile | T7 | S-1 | P2 | M | sonnet |
| R-12 i18n 碎片 | T1/T7/T12 | S-1/3/4 | P1 | S | haiku |
| R-13 表單 a11y | T6 | S-6 | cond OQ-1 | S | sonnet |
| R-14 modal focus | T6 | S-1/2 | cond OQ-1 | M | sonnet |
| R-15 APG tabs+live | T6 | S-1/2 | cond OQ-1 | M | sonnet |
| R-16 Konva 鍵盤 | T6 | S-1 | v2 | L | opus |
| R-17 nginx gzip | T10 | 全域 | P1 | S | haiku |
| R-18 字體/docker | T10 | 全域 | P2/P3 | S | haiku |
| R-19 token 語義色 | T8 | S-1/6 | P2 | M | sonnet |
| R-20 登入 redirect/tab | T13 | S-6/1 | P2 | S | sonnet |
| R-21 numerology 導航 | KU-6 | S-8 | cond OQ-4 | S | haiku |

主題涵蓋:T1(R-01/02/12)· T2(R-03)· T3(R-04)· T4(R-05/06)· T5(R-07/08)· T6(R-13/14/15/16)· T7(R-10/11/12)· T8(R-19)· T9(v2,OQ-5)· T10(R-17/18)· T11(R-09)· T12(R-12)· T13(R-20)· T14(R-08)。全 14 主題有落點。

---

## 三維自檢(model-judged,advisory)

- **completeness**:14 主題全部映射至需求或明列 v2/park(T9→v2 OQ-5、Konva→v2 OQ-1、F-14→park);assessment 優先矩陣每格有主題。**PASS**。
- **correctness**:每 MUST/SHOULD 有 ≥1 Given/When/Then;結構性可由 Vitest/Jest 驗證(index 命中、409 契約、aria 屬性、Content-Encoding);量化目標明標 UAT 不假裝單元涵蓋(D-16)。**PASS**。
- **consistency**:對照 CDDN-SPEC.md(§2.1 回收站、§2.4 版本、§8 重建、§14 效能目標)——需求與其一致且不改寫該 spec;WORKS-WELL 17 項於相關需求標保留註記,無回歸矛盾。CDDN-SPEC §2.6 過時處記為 design 建議不在此改。已讀檔:CDDN-SPEC.md、5 份 notes-lens、findings.md、audit-charter.md。**PASS**。
