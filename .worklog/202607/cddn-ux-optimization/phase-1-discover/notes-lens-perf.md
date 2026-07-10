# notes-lens-perf — L5 效能工程稽核

> Attribution: authored by Forge performance-engineering lens (general-purpose subagent, model
> sonnet, agentId a0c2223b4db090e29), dispatched by conductor 2026-07-09, change
> cddn-ux-optimization phase-1-discover. Persisted verbatim by conductor per dispatch-hygiene.md.
> Inputs: stack-react-next skill (Forge), notes-audit-charter.md, codebase-map-cddn.md,
> cddn frontend/backend/nginx/docker sources. No u-team charter (engineering perf outside u-team scope).

## STATUS

DONE_WITH_CONCERNS — KU-5 已解決(後端 regex 搜尋,非 text index);稽核範圍全覆蓋;7 項 HIGH/CRITICAL 發現需要行動。

## CONCLUSIONS

### [CRITICAL-1] 後端搜尋無 text index,使用 `$regex` 全集合掃描
- **Area:** 後端 / Dashboard 搜尋
- **Evidence:** `packages/backend/src/notes/notes.service.ts:63` — `filter['$or'] = [{ title: { $regex: escaped, $options: 'i' } }]`;`note.schema.ts` 無 `title` text index(只有 `userId+updatedAt`、`userId+deletedAt`、`sharedWith`、`userId+type+targetUserId`、`userId+clientId+deletedAt` 五個 compound index)。
- **KU-5 解決:** 搜尋是**後端 regex**,無 text index — 1000 筆以上時每次搜尋做全 collection scan(雖有 `userId` prefix index,`$regex` 在子集內仍線性掃描)。
- **Impact:** 搜尋目標 <300ms,regex scan 在幾千筆資料後很快退化至秒級。
- **Recommendation:** `title` 建 text index(`NoteSchema.index({ title: 'text' })`)+ `$text` 查詢取代 `$regex`,或 Atlas Search。

### [CRITICAL-2] 版本重建:每次 getVersion/compare 串行讀取最多 19 個 patches
- **Area:** 後端 / Versioning
- **Evidence:** `versioning.service.ts:248-288` — `reconstructState()` 先找最近 snapshot(1 query),再讀所有 patches(1 query),最壞 snapshot_interval=20,patch 鏈 19 個。`compareVersions()` line 176-189 呼叫兩次 `reconstructState()`,總計 4 queries + in-memory `applyPatch` loop。`getVersion` line 159 先 `getVersionDoc`(額外 1 query)再 `reconstructState`(2 queries),共 3 queries。
- **Impact:** 深版本歷史每次點擊 3-4 DB round-trips;目標 <500ms;patch 含大型 canvas boardState JSON 時 diff/apply 代價可觀。
- **Recommendation:** 快取最近 reconstruct 結果(session-level),或讀時 snapshot;至少把 `compareVersions` 兩次重建合併成共享 snapshot query。

### [HIGH-1] nginx 沒有 gzip/brotli 壓縮
- **Evidence:** `nginx/nginx.conf` 全文沒有 `gzip on`、`gzip_types`、`brotli`;nginx:alpine 預設 gzip off;Next.js standalone 不自帶壓縮。
- **Impact:** Konva (~1.2MB) + TipTap (~800KB) + framer-motion (~400KB) 等 JS chunks 原始大小傳輸,保守估計 3× 膨脹,未壓縮 JS > 3MB。
- **Recommendation:** nginx 加 `gzip on; gzip_types text/html application/javascript application/json text/css; gzip_min_length 256; gzip_vary on;`(或 ngx_brotli)。

### [HIGH-2] framer-motion 靜態載入到 marketing 首頁,chunk 隔離未驗證
- **Evidence:** `packages/frontend/package.json:18` — `framer-motion: ^12.34.3` 無 dynamic import;`src/features/marketing/components/scroll-progress.tsx:4` 與 `hero-illustration.tsx:4` 靜態 import。
- **Impact:** 若 marketing 與 `(app)` 共享 chunk,Workbench 首次載入帶無關依賴(v12 min+gzip ~65KB,tree-shaking 後仍 >30KB)。
- **Recommendation:** 確認 framer-motion 只在 landing chunk;用 `dynamic(() => import('./hero-illustration'))` 延遲載入。

### [HIGH-3] Config Tree 在 WorkbenchLayout mount 時獨立 fetch,auth→note→configTree 串行瀑布
- **Evidence:** `workbench-layout.tsx:91` — `useConfigTree()`;`use-config-tree.ts:32` — mount 後才發請求。`AuthGuard._hasHydrated → useWorkbench fetchNote → mount → useConfigTree fetch` 三層串行。
- **Impact:** 進 Workbench 後 config-browser-tab spinner;全互動時間延遲 1-2 RTT。
- **Recommendation:** 在 `AppShell` 或 `(app)/layout.tsx` 層預載 config tree(與 feature flags 同層),或 Suspense + parallel fetch。

### [HIGH-4] config-items `buildTree` 是 3-query 串行
- **Evidence:** `config-items.service.ts:54-66` — 依序 `categoryModel.find()` → `sectionModel.find({$in})` → `itemModel.find({$in})`;batched 但每次 `/config-items/tree` 3 round-trips,無快取。
- **Impact:** 每個 Workbench 開啟 +2 額外 DB queries;config items 數百個時 payload 每次完整回傳。
- **Recommendation:** NestJS response cache(TTL 60s)或 sections/categories 並行化。

### [HIGH-5] 每次 autosave 後自動觸發版本 commit(雙請求),預設間隔 60s
- **Evidence:** `use-workbench.ts:112` — autosave PATCH 成功後立即 `apiPost(/notes/${noteId}/versions, { message: 'Auto-save' })`;`:167` 手動 save 亦同。每次 save = PATCH + POST 串行雙請求。
- **Impact:** 每分鐘雙請求,版本 DB 累積快;版本 POST 內部 `createVersion()` → `findNoteForUser` → 可能 `reconstructState`(3 queries)。
- **Recommendation:** 版本 commit 改後端事件觸發,或前端降頻(每 5 次 autosave 一次 commit),解耦 save 與 version 週期。

### [MEDIUM-1] `useCanvasStore.subscribe`(全狀態)在 WorkbenchLayout 觸發每次變更的 serialize()
- **Evidence:** `workbench-layout.tsx:183-193` — 訂閱**整個** store state(非 selector),任何變更(含 snapPreviewPoint 每次滑鼠移動)都呼叫 `serialize()`(Map→Array iteration)+ `updateBoardState`(排程 autosave)。
- **Impact:** 拖曳棋子時高頻 serialize + autosave debounce 重複清除。
- **Recommendation:** 改用 `subscribeWithSelector` middleware,只訂閱 `pieces` 和 `annotations`。

### [MEDIUM-2] 無 Docker resource limits,MongoDB 無連線池設定
- **Evidence:** `docker-compose.prod.yml` 無 `resources.limits`;`main.ts`/`app.module.ts` 無 Mongoose pool size 設定(預設 5-10)。
- **Recommendation:** 設 `deploy.resources.limits.memory`;backend 加 `maxPoolSize: 20`。

### [MEDIUM-3] 兩個 Noto TC 字體 `preload: false`,影響 FCP
- **Evidence:** `app/layout.tsx:17-27` — `Noto_Sans_TC` 和 `Noto_Serif_TC` 均 `preload: false`;主要 body font 未預載 → FOUT,FCP 延遲。
- **Recommendation:** `Noto_Sans_TC` 改 `preload: true`;`Noto_Serif_TC`(僅標題)維持 false。

## WHAT WORKS WELL

1. **Konva/react-konva 全部 dynamic import with `ssr: false`** — `workbench-shell.tsx:24-27`、`workbench-layout.tsx:37-57`;正確防止 SSR bundling Konva,符合 next.config.js `canvas: 'commonjs canvas'` external。
2. **Piece, BoardBackground 都有 `React.memo`** — `piece.tsx:59`、`board-background.tsx:43`;Layer 0 不因 piece 移動重渲。
3. **ChessBoard 使用精確 Zustand selector(4 個獨立 selector)** — `chess-board.tsx:126-130`。
4. **版本 schema 有正確複合 index** — `note-version.schema.ts:44-51`:`{noteId, version}` unique + `{noteId, type, version: -1}`;snapshot 查詢命中第二個 index。
5. **jsPDF 是 dynamic import**(`pdf-export.ts:76`)— 僅在使用者觸發時載入,不在初始 bundle。
6. **nginx 對 `/_next/static/` 設 365d immutable cache** — `nginx.conf:104-107`。
7. **Azure Speech SDK 並非 npm 依賴** — ASR 透過 WebSocket + AudioWorklet(`public/worklets/pcm-processor.js`)實作,SDK 重量不入 bundle。

## EVIDENCE

| ID | File:Line | 類型 |
|----|-----------|------|
| CRITICAL-1 | `backend/src/notes/notes.service.ts:63`, `note.schema.ts:66-83` | 搜尋無 text index |
| CRITICAL-2 | `versioning.service.ts:248-288, 171-191` | patch 重建串行 |
| HIGH-1 | `nginx/nginx.conf`(全文無 gzip) | 無壓縮 |
| HIGH-2 | `frontend/package.json:18`, `marketing/scroll-progress.tsx:4` | framer-motion 靜態 |
| HIGH-3 | `workbench-layout.tsx:91`, `use-config-tree.ts:32` | config tree waterfall |
| HIGH-4 | `config-items.service.ts:54-66` | 3-query tree build |
| HIGH-5 | `use-workbench.ts:112, 167` | autosave 雙請求 |
| MEDIUM-1 | `workbench-layout.tsx:183-193` | 全 store subscribe |
| MEDIUM-2 | `docker-compose.prod.yml`(無 limits) | 無資源限制 |
| MEDIUM-3 | `app/layout.tsx:17-27` | preload: false |

## ARTIFACTS

無(靜態分析,無寫入)。

## RISKS-UNKNOWNS

1. **framer-motion chunk isolation 需 build 驗證**:需實際 `next build --analyze` 確認 chunk 歸屬。
2. **Canvas snapshot 大小未知**:32 棋子 JSON + annotations 的實際 byte 大小(影響 CRITICAL-2 時間)需實測。
3. **版本號累積速度**:autosave 每分鐘一次 → snapshot_interval=20 → patch 鏈上限 19 可控;頻繁手動 save 會加快。
4. **config-items 資料量**:<100 items 時影響有限;若種子資料大量(scripts/seed-meet1350-config.ts)升為 CRITICAL。

## NEXT

效能修復優先序(建議 Task Planner 據此排 tasks):
1. **P1(Dashboard 核心 + 搜尋 SLA)**:CRITICAL-1 — text index + `$text` 查詢。
2. **P1(部署層,改動小影響大)**:HIGH-1 — nginx gzip,單行改動。
3. **P2(Workbench 開啟體驗)**:HIGH-3 configTree 預載;HIGH-4 buildTree cache。
4. **P2(版本控制穩定性+效能)**:CRITICAL-2 versioning cache/降 query 數;HIGH-5 解耦 autosave 與 version commit。
5. **P3(部署安全+長期)**:MEDIUM-2 docker limits;MEDIUM-3 字體 preload;MEDIUM-1 subscribeWithSelector。

STATUS: DONE_WITH_CONCERNS
