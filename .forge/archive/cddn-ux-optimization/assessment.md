# CDDN 現況診斷 — cddn-ux-optimization

> 綜合 6 個 lens 審計(使用流程 / UI / 操作體驗 / 前端可行性 / 效能工程 + 審計憲章)的 60+ 原始發現,收斂為 14 主題。診斷形狀採 u-team audit current-state-diagnosis(Observed friction / Evidence / Likely cause / Affected users+impact / Priority / Dependencies)。證據 file:line 在 phase-1 各 `notes-lens-*.md`。審計對象:cddn @ `0eaad496`(2026-07-09),靜態程式碼審計(未實跑)。

## 執行摘要(裁決:REVISE)

CDDN 核心架構健全(Konva canvas、dnd-kit、Tiptap、WebSocket ASR、三主題 token 系統、版本 diff 引擎、響應式斷點皆正確實作),但**四個維度各有系統性缺口**,合計使 S-1(Workbench 全流程)、S-2(Dashboard)、S-4(版本歷史)三個高價值情境的體驗或可用性受損:

1. **資料安全有一個 CRITICAL 未防護點**:多分頁 autosave 靜默互蓋,命理師的棋盤/富文本可永久遺失且無警告(唯一不可逆風險,必須最先修)。
2. **版本歷史情境(S-4)當前不可達**:Versions tab 被註解隱藏、還原無確認框、時間軸硬編英文——後端與組件皆就緒,缺口在前端接線與 i18n。
3. **回收站是規格落差**:CDDN-SPEC §2.1 明文承諾回收站,後端 API 齊備,前端零入口,誤刪不可自助復原。
4. **a11y 系統性缺席**:全站 aria-live=0、假 tab、modal 無 focus trap、Konva 畫布對鍵盤/讀屏 100% 不可用——嚴重度取決於「是否以 WCAG 2.2 AA 為目標」(待 PO)。
5. **效能有兩個 CRITICAL 規模化風險**:搜尋用 `$regex` 無 text index、版本重建每次 3-4 DB round-trips;另有一個單行速贏(nginx 無 gzip,>3MB 未壓縮 JS)。

裁決 **REVISE**:非 REJECT(架構正確、多數缺口是接線而非重寫),非 PASS(存在資料損失風險與情境不可達)。優化必須在不回歸 17 項 WORKS-WELL 資產的前提下進行。

## 各維度裁決

| 維度 | 裁決 | 一句話診斷 | 主要主題 |
|------|------|-----------|---------|
| 使用流程 / IA | REVISE | 巢狀三層 tab 是認知負擔主源;版本/回收站兩個主任務入口缺失;登入不回目標 URL | T1 T2 T13 |
| UI 介面(互動+視覺) | REVISE | token 主幹扎實但 note-type/settings 有硬編色碎片(深色主題失色);版本時間軸整段英文 | T1 T8 T12 |
| 操作體驗(含 a11y) | REVISE→視 OQ-1 | 語意骨架部分正確(modal role、role=alert)但 focus 管理、tab 語意、live-region、畫布鍵盤全缺 | T6 T7 |
| 效能 | REVISE | 感知效能(載入瀑布、SSE 無 timeout)+ 工程效能(搜尋 regex、版本重建、無 gzip)雙缺口 | T4 T5 T10 T11 T14 |
| 資料安全(橫切) | CRITICAL | autosave 多分頁靜默互蓋,唯一不可逆損失 | T3 |

## 14 主題診斷卡(依 user-impact 排序)

### T3 — autosave 多分頁靜默互蓋【CRITICAL / 資料安全】
- **Observed friction**:命理師在兩視窗編輯同一筆記,最後 PATCH 勝出,另一視窗的棋盤或富文本永久遺失,零警告。
- **Evidence**:`use-workbench.ts:167` `findByIdAndUpdate($set,dto)` 無版本號/updatedAt guard(notes-lens-feasibility F-1)。
- **Likely cause**:PATCH 無樂觀鎖;SaveStatus enum 無 conflict 態。
- **Affected+impact**:P-A 命理師;不可逆資料損失,信任崩壞級。
- **Priority**:P1 最高(唯一不可逆)。**Effort M**(後端 expectedUpdatedAt→409 + 前端 conflict 態)。
- **Dependencies**:擴充 SaveStatus 四態(保留:WW SaveStatus)。

### T1 — 版本歷史被隱藏且半成品【CRITICAL→視 OQ-3】
- **Observed friction**:S-4「版本歷史瀏覽/還原」在 Workbench 完全無入口;即使恢復,還原無確認框(誤觸覆蓋未儲存變更)且時間軸整段英文。
- **Evidence**:`side-panel.tsx:280-282`(Versions tab 註解)、`version-timeline.tsx:35,41,84`(硬編英文)、`:79-86`(還原無確認)(notes-lens-flow F1/F8, notes-lens-ui F-01/F-02/F-04, notes-lens-usability F-10)。
- **Likely cause**:「未完成即隱藏」——後端 API + VersionTimeline 組件皆就緒,缺 tab 接線 + i18n + 確認框。註解字串 "hidden for now — re-enable when ready"。
- **Affected+impact**:P-A;S-4 主任務不可達;還原為破壞性操作卻無防護。
- **Priority**:P1(若 OQ-3=本輪恢復)。**Effort M**。
- **Dependencies**:OQ-3(是否恢復);重用 ConfirmDialog(保留:WW ConfirmDialog)。

### T2 — 回收站/還原無 UI【CRITICAL→HIGH,規格落差】
- **Observed friction**:軟刪除筆記後無法自助還原,誤刪即需手打 API 或找 master 支援。
- **Evidence**:後端 `GET /notes/trash`+`POST /:id/restore` 齊備,`dashboard-view.tsx` 零回收站入口,`use-notes.ts` 有 `restoreNote` 未曝出(notes-lens-flow F2, notes-lens-ui F-03, notes-lens-usability F-3, notes-lens-feasibility F-9)。
- **Likely cause**:規格落差——CDDN-SPEC §2.1 承諾回收站,前端未建入口。
- **Affected+impact**:全體使用者;資料誤刪不可自助復原,增 master 支援成本。
- **Priority**:P1(補已承諾規格 + 資料安全)。**Effort M**(既有 API 接線 + toast undo 或回收站頁)。
- **Dependencies**:無(純接線)。

### T6 — a11y 系統性缺席【CRITICAL→視 OQ-1】
- **Observed friction**:鍵盤/讀屏使用者無法排盤(Konva 100% 不可用)、聽不到 ASR/AI 串流、tab 無選中語意、modal 焦點逸出。
- **Evidence**:全站 aria-live=0/role=tab=0/skip-link=0;`chess-board.tsx:296-333`(Konva 無鍵盤)、`modal.tsx:50-86`(無 focus trap)、`side-panel.tsx:293-308`(假 tab)、`transcript-display.tsx:51-71`(無 role=log)(notes-lens-usability F-1..F-6)。
- **Likely cause**:a11y 未納入原始開發判準。
- **Affected+impact**:鍵盤-only / 讀屏 / 低視力使用者;若 WCAG 2.2 AA 為目標則多項 CRITICAL。
- **Priority**:條件性。表單/modal/tab/live-region=P2(S~M,惠及全體鍵盤使用者);Konva 鍵盤替代=v2(L,大工程)。**Effort S~L**。
- **Dependencies**:**OQ-1**(WCAG 目標等級)決定整組嚴重度與範圍。

### T4 — 搜尋效能鏈【CRITICAL(規模化後)】
- **Observed friction**:1000 筆時搜尋退化至秒級;快速輸入時每字一次後端查詢,列表抖動。
- **Evidence**:`notes.service.ts:63` `$regex` 無 text index(`note.schema.ts` 五個 compound index 無 title text);`dashboard-view.tsx:55-58` 無 debounce(notes-lens-perf CRITICAL-1, notes-lens-feasibility F-5/F-6)。
- **Likely cause**:regex 全集合掃描 + 無前端節流。
- **Affected+impact**:全體;違反 §14 搜尋 <300ms 目標(資料增長後)。
- **Priority**:P1(SLA 風險)。**Effort**:debounce=S(速贏)、text index+$text 查詢=M。
- **Dependencies**:量化達標需實測(標 UAT)。

### T5 — Workbench 首載三段瀑布【HIGH】
- **Observed friction**:開 Workbench 先 Spinner→canvas 初始化→命理宮格填入,感知≥3 RTT。
- **Evidence**:`workbench-layout.tsx:168`(note→targetUser 串行)、`use-config-tree.ts:32`(mount 後才 fetch)、`config-items.service.ts:54-66`(3-query 串行 build)(notes-lens-feasibility F-2, notes-lens-perf HIGH-3/HIGH-4)。
- **Likely cause**:串行相依 + config tree 無預載無快取。
- **Affected+impact**:P-A;違反 S-1 首字 <3s 整體感知。
- **Priority**:P2。**Effort M**(Promise.all 首載並行 + configTree 預載/60s cache)。
- **Dependencies**:無。

### T14 — 版本重建與 autosave 後端成本【HIGH】
- **Observed friction**:深版本歷史每次點擊 3-4 DB round-trips;每次 autosave 觸發 PATCH+版本 commit 雙請求。
- **Evidence**:`versioning.service.ts:248-288`(patch 鏈重建)、`use-workbench.ts:112`(autosave 後即 POST version)(notes-lens-perf CRITICAL-2/HIGH-5)。
- **Likely cause**:compareVersions 兩次重建未共享 snapshot;save 與 version 週期耦合。
- **Affected+impact**:P-A;違反 §8 重建 <500ms(深歷史);版本 DB 快速累積。
- **Priority**:P2。**Effort M**(共享 snapshot query + 解耦 autosave/version commit)。
- **Dependencies**:量化達標標 UAT。

### T7 — ASR 體驗群【HIGH】
- **Observed friction**:切 tab 卸載 RecordingPanel 靜默斷錄音;原始 enum 狀態外洩使用者;長錄音 base64 逐字元迴圈卡頓;store singleton 跨分頁洩漏字幕。
- **Evidence**:`side-panel.tsx:311-370`(切 tab 卸載)、`recording-panel.tsx:168`(enum 外洩)、`use-transcription.ts:121-127`(逐字元)/`:26`(module singleton)(notes-lens-usability F-7/F-8, notes-lens-ui F-07, notes-lens-feasibility F-4/F-7)。
- **Likely cause**:tab 內容卸載而非隱藏;錄音狀態未提升至 workbench 層;store 模組級。
- **Affected+impact**:P-A;「邊錄邊查 Prompt」合理操作靜默中斷;多分頁狀態混亂。
- **Priority**:HIGH。**Effort**:base64 btoa=S(速贏)、enum i18n=S、隱藏而非卸載=M、store per-instance=M。
- **Dependencies**:store 跨分頁影響部分繫於 OQ-2(行動是否一等)。

### T8 — 主題 token 繞過【HIGH】
- **Observed friction**:note-type 徽章與 settings 錯誤訊息硬編 `bg-blue-500/15`、`bg-red-100 text-red-700`,深色/mystic 主題下失色或不可讀。
- **Evidence**:`workbench-header.tsx:90-91`、`profile-settings.tsx:16,212,385...`(notes-lens-ui F-05/F-06)。
- **Likely cause**:token 系統未涵蓋 note-type 語義色與部分 danger 態。
- **Affected+impact**:深色/mystic 主題使用者;對比度無保證。
- **Priority**:HIGH。**Effort M**(新增語義 token,不動既有主幹——保留:WW token 系統)。
- **Dependencies**:無。

### T13 — 流程/導航【HIGH→MEDIUM】
- **Observed friction**:深連結登入後一律掉回 dashboard(遺失目標);feature-flag 關閉時側欄 tab 靜默消失;進 workbench 失去全域導航;全站無麵包屑。
- **Evidence**:`auth-guard.tsx:24`/`login-form.tsx:32`(不帶目標)、`side-panel.tsx:185,278-285`(tab 消失)、`bottom-nav-bar.tsx:105`(workbench 無 nav)(notes-lens-flow F4/F5/F6/F7)。
- **Likely cause**:登入 redirect 硬編 dashboard;tab 依 flag 動態顯隱而非 disabled 態。
- **Affected+impact**:全體;書籤/深連結體驗斷裂;肌肉記憶失效。
- **Priority**:登入回目標 URL=P2(高頻痛點);tab disabled 態=P2;麵包屑=P3。**Effort**:redirect query=S、tab disabled=S、麵包屑=M。
- **Dependencies**:無。

### T11 — SSE 韌性【HIGH】
- **Observed friction**:GPT-4o 逾時時 Prompt 執行框永久卡 spinner,須重整頁面。
- **Evidence**:`api-stream.ts:44`(fetch 無 signal)、`use-chat.ts:80`(for-await 無 timeout)(notes-lens-feasibility F-3)。
- **Likely cause**:串流無 AbortController/timeout。
- **Affected+impact**:P-A;S-3 執行卡死影響留存。
- **Priority**:HIGH。**Effort S**(AbortSignal + 30s timeout→error 態,速贏)。
- **Dependencies**:無。

### T10 — 部署層速贏【HIGH(gzip 單行)】
- **Observed friction**:>3MB 未壓縮 JS 傳輸;body 字體未預載致 FOUT;docker 無資源限制。
- **Evidence**:`nginx.conf`(全文無 gzip)、`app/layout.tsx:17-27`(Noto preload:false)、`docker-compose.prod.yml`(無 limits)(notes-lens-perf HIGH-1/MED-2/MED-3)。
- **Likely cause**:nginx:alpine 預設 gzip off;字體預載未設。
- **Affected+impact**:全體首載;gzip 影響最大且單行修復。
- **Priority**:gzip=P1 速贏;字體 preload=P2;docker limits=P3。**Effort S**(全部單行/少行)。
- **Dependencies**:framer-motion chunk 隔離需 build --analyze 驗證。

### T12 — i18n 硬編英文碎片【MEDIUM(聚合後 HIGH)】
- **Observed friction**:版本時間軸、ASR 狀態、Tiptap 工具列 title 對 zh-Hant 主要使用者顯示英文。
- **Evidence**:`version-timeline.tsx:35,41,84`、`recording-panel.tsx:167-169`、`rich-text-editor.tsx:73-149`(notes-lens-ui F-01/F-07/F-13, notes-lens-usability F-8)。
- **Likely cause**:硬編字串未走 next-intl(部分 key 已存在 zh-Hant.json)。
- **Affected+impact**:zh-Hant 命理師;技術字串外洩。
- **Priority**:P1 速贏(彙整為單一 i18n 化需求;多數 key 已存在)。**Effort S**。
- **Dependencies**:與 T1 時間軸 i18n 同批。

### T9 — 「已建成但無入口」的死功能【HIGH→建議 v2】
- **Observed friction**:自由標註(SPEC §2.2)資料層完整但無繪製 UI;DivinationTerm extension 完整但工具列無按鈕、config-items 未做 tooltip 來源。
- **Evidence**:`chess-board.tsx:327`(空 Layer)、`canvas-store.ts:220-234`(annotation actions 存在)、`divination-term.ts`(extension 完整,grep 無 UI 呼叫)(notes-lens-flow F3, notes-lens-ui F-08, notes-lens-feasibility F-8)。
- **Likely cause**:資料/extension 層先行,UI 入口未建。
- **Affected+impact**:P-A;§2.2 標記能力缺失,但屬「未建功能」非「壞掉功能」。
- **Priority**:**建議 v2**(L 級新建,越本輪 scope-guard)。**Effort L**。
- **Dependencies**:**OQ-5**(是否納入本輪)。

## 優先矩陣(user-impact × implementation-effort)

```
              低成本 S              中成本 M                高成本 L
高衝擊  ┌─────────────────────┬──────────────────────┬─────────────────┐
        │ ★速贏(先做)         │ ★核心投資            │                 │
        │ T10 gzip            │ T3 autosave 樂觀鎖   │ T6 Konva 鍵盤   │
        │ T12 i18n 碎片       │ T2 回收站 UI         │  (v2 known-gap) │
        │ T4 debounce         │ T1 tab 恢復+確認框   │ T9 標註+術語    │
        │ T11 SSE abort       │ T4 text index        │  (v2)           │
        │ T7 base64/enum i18n │ T5 載入瀑布並行      │                 │
        │ T13 redirect/tab    │ T8 token 化          │                 │
        │ T10 字體 preload    │ T14 版本解耦/cache   │                 │
        │                     │ T7 store per-inst    │                 │
        │                     │ T6 表單/modal/tab a11y│                 │
中衝擊  │ T13 麵包屑(P3)      │ T5 configTree cache  │                 │
        │ T10 docker limits   │                      │                 │
低衝擊  │ numerology 導航修正  │                      │ F-14 空白態插畫 │
        │                     │                      │ (park:純美化)   │
        └─────────────────────┴──────────────────────┴─────────────────┘
```
讀法:左上先做(高回報低風險→M1 速贏),中欄核心(→M2/M3),右上大工程(v2 或 park)。

## WORKS-WELL 保留清單(優化不可回歸 — 硬約束)

優化任一相關需求時,下列 17 項資產必須維持:

| # | 資產 | 關聯需求(不可回歸) |
|---|------|---------------------|
| 1 | 三主題 token 系統(light/dark/mystic 完整 CSS 變數) | T8 只新增語義 token,不動主幹 |
| 2 | ConfirmDialog + variant=danger 模式 | T1 還原確認框重用此元件 |
| 3 | SaveStatus 四態(saved/unsaved/saving/error) | T3 只擴充 conflict 態,不破壞四態 |
| 4 | Konva dynamic import + React.memo + 精確 selector | T5 效能優化不退回既有正確模式 |
| 5 | 版本複合 index(noteId+version) | T14 不動既有 index |
| 6 | jsPDF 動態載入 | 不入初始 bundle |
| 7 | nginx `/_next/static/` 365d immutable cache | T10 gzip 為新增,不動 cache |
| 8 | reduced-motion 實作(globals.css + SVG media query) | T6 a11y 不回歸前庭保護 |
| 9 | 44px 觸控目標 | a11y 優化不縮小 |
| 10 | dnd-kit 三 sensor(含已註冊 KeyboardSensor) | T6 tab a11y 不破壞既有 dnd 鍵盤路徑 |
| 11 | SSE 漸進渲染(placeholder+chunk append) | T11 abort 不破壞漸進渲染 |
| 12 | 結構化 ApiError.code | 新錯誤態沿用機器可讀 code |
| 13 | 觸控手勢 + safe-area(env inset) | 行動不回歸 |
| 14 | autosave 快照清空模式(in-flight 保護) | T3 樂觀鎖建於此之上 |
| 15 | 公開分享錯誤態文案(404/410) | 不回歸 |
| 16 | modal 語意骨架(role=dialog+aria-modal+aria-labelledby+Esc) | T6 只補 focus 管理,骨架保留 |
| 17 | 表單 role=alert(12 處)+ Input label 綁定 | T6 只補 aria-describedby/aria-invalid,不移除 role=alert |

## Known-Unknowns 裁決結果(phase-1 已裁決,此處彙整)

| KU | 裁決 | 對本輪影響 |
|----|------|-----------|
| KU-1 行動裝置 | 部分解決:responsive 已完整實作;「是否正式支援目標」→ **OQ-2** | 決定 T7 mobile 子項優先序 |
| KU-2 ASR↔Canvas 空間關係 | 解決:desktop 三欄零整合、mobile 不可同屏 | 對讀屏本不存在(併入 T6) |
| KU-3 分享完整度 | 解決:完整實作非骨架(UI+公開頁+錯誤態) | S-7 本輪不需補完;CDDN-SPEC §2.6 已過時(記為建議) |
| KU-4 DivinationTerm | 解決:extension 完整、UI 入口零(死功能) | 併入 T9 → 建議 v2(OQ-5) |
| KU-5 搜尋實作 | 解決:後端 MongoDB $regex 無 text index | T4 修復方向確定(text index) |
| KU-6 numerology 定位 | **未解決 → OQ-4** | 建議維持 master-only + 修導航,不擴功能 |
| KU-7 自由標註 | 解決:store/undo/serialize 全備、繪製 UI 缺席 | 併入 T9 → 建議 v2(OQ-5) |

診斷完。裁決 REVISE — reopen 條件:PO 對五個 OPEN QUESTION(見 spec-delta)裁決後,受 conditional 標記的需求方能定案納入本輪。
