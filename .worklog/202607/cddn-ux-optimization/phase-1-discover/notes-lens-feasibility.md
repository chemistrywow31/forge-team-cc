# notes-lens-feasibility — L4 前端可行性(操作體驗×效能感知)審查

> Attribution: authored by u-team Frontend Feasibility Reviewer lens (general-purpose subagent,
> model sonnet, agentId abd0e854c5505f88e), dispatched by conductor 2026-07-09, change
> cddn-ux-optimization phase-1-discover. Persisted verbatim by conductor per dispatch-hygiene.md.
> Inputs: frontend-feasibility-reviewer charter + frontend-feasibility-gate skill (u-team),
> notes-audit-charter.md, codebase-map-cddn.md, cddn frontend + shared types + backend controllers.

## STATUS

DONE_WITH_CONCERNS

## CONCLUSIONS

整體可行性：**REVISE**。核心架構（Konva canvas、dnd-kit、Tiptap、WebSocket ASR）設計正確,觸控手勢與響應式斷點均有實作。但有一個 CRITICAL 缺口(autosave 衝突無防護),三個 HIGH 問題(載入瀑布、SSE 流無 timeout/中止、ASR PCM base64 效能),以及幾個 MEDIUM/LOW 項目,合計影響 S-1/S-2/S-3 的感知效能與資料安全。

## EVIDENCE — 按嚴重度排列

### CRITICAL

**F-1:Workbench autosave 無 last-write-wins 保護 / 衝突靜默覆蓋**
- 面積:`use-workbench.ts:167` — `findByIdAndUpdate($set, dto, {new:true})` 無任何版本號或 updatedAt guard;`use-workbench.ts:100–120` 已快照 payload 再清空(避免 in-flight 遺漏),但多分頁同一筆記的最後 PATCH 勝出且無警告。
- 使用者可見後果:命理師在兩個視窗編輯同一筆記,靜默互蓋棋盤或富文本,資料永久丟失。
- 建議:後端 PATCH `/notes/:id` 增加 `expectedUpdatedAt` 欄位,回 409 CONFLICT;前端 saveStatus 新增 `'conflict'` 態並提示「另一視窗已更新,請重新整理」。

### HIGH

**F-2:Workbench 初次載入三段瀑布(note → targetUser → configTree)**
- 面積:`workbench-layout.tsx:168` — `noteTargetUserId = note ? note.targetUserId : undefined`,`use-target-user.ts:94` 的 guard `!noteTargetResolved` 強制第二個請求只能在 note 回來後啟動;`useConfigTree()` 是獨立 hook 但也在同一元件層,三個請求串行或至多二並一。
- 使用者可見後果:命理師開啟 Workbench 先見 Spinner,再等 canvas 初始化,再等命理宮格填入,感知至少 3 RTT,違反 S-1 「ASR 首字 <3s」整體目標。
- 建議:後端 `GET /notes/:id` 回傳時 embed `divinationProfile`(note 本身已有 `targetUserId`),或 frontend 用 `Promise.all([fetchNote, fetchMe])` 並行首次載入。

**F-3:SSE 串流無 AbortController / timeout 防護**
- 面積:`api-stream.ts:44` — `fetch()` 無 `signal` 參數;`use-chat.ts:80` for-await-of 無逾時終止。若後端掛住,reader 永遠不 done,`sending` 永遠 true,UI 永久鎖住。
- 使用者可見後果:GPT-4o 偶發逾時時,Prompt 執行框卡在 spinner,使用者必須重整頁面(S-3 嚴重影響留存)。
- 建議:`apiStream` 加 `AbortSignal` 參數;`use-chat.ts` 設 30s `setTimeout` 呼叫 abort,並設 `error` 態顯示「回應逾時,請重試」。

**F-4:ASR PCM base64 編碼 — 每 chunk 逐字元迴圈效能問題**
- 面積:`use-transcription.ts:121–127` — `for(let i=0; i<bytes.byteLength; i++) binary += String.fromCharCode(...)` 字串累加,16kHz mono 典型 chunk ~2KB,每秒 ~10 chunks;字串拼接在舊版 V8 有 O(n²) 退化風險。
- 使用者可見後果:長時間錄音(>5 分鐘)可能造成 UI thread 卡頓,ASR 延遲上升,違反「首字 <3s」目標。
- 建議:改用 `btoa(String.fromCharCode(...new Uint8Array(chunk)))` spread 或在 AudioWorklet 側直接傳 base64。

### MEDIUM

**F-5:Dashboard 搜尋確認為後端 MongoDB regex(非前端過濾)——解決 KU-5**
- 面積:`use-notes.ts:43–49` — `search` 參數傳入後端;`notes.service.ts:63` — `$regex: escaped, $options: 'i'` on `title` 欄位,無 text index。
- 使用者可見後果:1000 筆時每次搜尋做全集合 regex 掃描,300ms 目標在資料增長後不保。
- 建議:MongoDB `title` 欄位加 text index 或 regex index;或標示為效能已知限制並加監控。

**F-6:Dashboard 搜尋有 search-triggered fetch 但無 debounce**
- 面積:`dashboard-view.tsx:55–58` — `handleSearch` 直接 `setSearch(value)` 觸發 `useNotes` re-fetch,無 debounce;每次 keystroke 都打 API。
- 使用者可見後果:快速輸入時每字一次後端 regex 查詢,高延遲環境下 notes 列表抖動。
- 建議:`handleSearch` 加 300ms debounce 後再 setSearch。

**F-7:ASR WebSocket Zustand store 為 module-level singleton,多 Workbench tabs 共享狀態**
- 面積:`use-transcription.ts:26` — `create<TranscriptionState>` 在模組頂層,同一瀏覽器所有 tabs 共用同一份 transcriptionStore。
- 使用者可見後果:同時開兩個 Workbench tab,A tab 的轉錄字幕會洩漏到 B tab;connectionState 混亂。
- 建議:改用 `useRef` + `useState` 封裝 local store,或以 `noteId` 為 key 的 Map store。

**F-8:Canvas Layer 2 Annotation 在 chess-board.tsx 為空 `<Layer />`(KU-7 確認)**
- 面積:`chess-board.tsx:327` — `<Layer />` 無任何子元素;`canvas-store.ts` 有 `addAnnotation/removeAnnotation/updateAnnotation` 但無元件渲染它們。
- 使用者可見後果:CDDN-SPEC §2.2「自由標註(箭頭/圓圈)」功能缺口,Layer 2 已預留但 UI 未實作。
- 建議:列入 backlog 或明確在 spec 標記「v2 實作」。

### LOW

**F-9:Dashboard 刪除無 Undo(只有確認 Dialog)**
- 面積:`dashboard-view.tsx:65–73`,`deleteNote` 直接 `apiDelete`,無樂觀更新,無 toast+undo。
- 後果:S-2 成功判準「刪除有 Undo 或確認」——目前只有確認,無 Undo;剛刪的筆記要去回收站才能還原,入口可發現性低。
- 建議:刪除後顯示 toast「已移至回收站 · 復原」(5s),點擊呼叫 `restoreNote`。

**F-10:Public share 頁面(`/share/[token]`)無認證需求確認——解決 KU-3**
- 面積:`/app/(public)/share/[token]/page.tsx:60` 直接呼叫 `apiFetch<ShareLinkNoteView>(/sharing/share-links/${token})`,無 auth header;路由在 `(public)/` group,不套 auth layout。分享功能路由確認**已實作且可用**,非骨架。

## 運作良好(WORKS WELL)

1. **響應式 Workbench 三區域分頁(KU-1 解決)**:`workbench-shell.tsx:203/246` 以 `isMobile`(閾值 `<1024px`,`use-is-mobile.ts:5`)動態切換三欄→Tab 佈局;底部 nav 有 `env(safe-area-inset-bottom)` 保護(`workbench-shell.tsx:255`);觸控手勢已實作(`use-touch-gestures.ts`:單指平移＋雙指縮放＋點觸放棋),canvas ResizeObserver + orientationchange 雙重保護(`chess-board.tsx:96–117`)。
2. **Autosave 快照清空模式**:`use-workbench.ts:100–102` 先快照 payload 再清空 ref,避免 in-flight 期間的編輯遺失,設計正確。
3. **SSE 串流漸進渲染**:`use-chat.ts:86–106` streaming placeholder + chunk append,`done` 事件替換,`error` 事件清除懸掛訊息,感知效能良好。
4. **dnd-kit 三感測器完整(Pointer/Touch/Keyboard)**:`note-block-list.tsx:391–394` 同時支援滑鼠、觸控、鍵盤拖曳排序。
5. **API 錯誤碼結構化**:`api.ts` `ApiError.code` 機器可讀(`SHARE_LINK_EXPIRED`、`NOT_FOUND` 等),前端可針對性顯示(public share page 已示範);搜尋為後端 server-side,非前端過濾(KU-5 確認)。

## ARTIFACTS

無(本次為返回文字審計,不產出檔案)

## RISKS-UNKNOWNS

| # | 殘留未知 | 影響 |
|---|---------|------|
| R-1 | ASR Zustand store singleton 在生產多分頁行為未驗證(F-7) | HIGH — 難以重現但使用者可能撞見 |
| R-2 | MongoDB `title` regex 查詢在 1000+ 筆時的實測延遲(F-5/F-6) | MEDIUM — 需壓測 |
| R-3 | `full-board-preview.tsx`(591行)和 `note-block-item.tsx`(504行)無元件測試,PDF export 兩段掛載機制迴圈依賴 `exporting` state,若 canvas ref 未就緒會靜默失敗 | MEDIUM |
| R-4 | 分享功能(KU-3)已確認路由可用,但 `sharing` feature 元件無測試,`/api/sharing/share-links` backend e2e 覆蓋情況需確認 | LOW |

## NEXT

優先動作(照嚴重度):
1. **F-1(CRITICAL)**:後端 PATCH 加 `expectedUpdatedAt` 樂觀鎖;前端 saveStatus 新增 `'conflict'` + UI 提示。
2. **F-3(HIGH)**:`apiStream` 加 AbortSignal,`use-chat` 加 30s timeout → `error` 態。
3. **F-4(HIGH)**:ASR `sendAudioChunk` 改一行 btoa 取代逐字元迴圈。
4. **F-2(HIGH)**:評估後端 note embed divinationProfile,或 Promise.all 首次並行載入。
5. **F-6(MEDIUM)**:Dashboard search debounce 300ms。
6. **F-7(MEDIUM)**:ASR store 改 per-instance。
7. **F-8(MEDIUM)**:Annotation Layer 2 列入 spec backlog 並明確標記版本。

STATUS: DONE_WITH_CONCERNS
