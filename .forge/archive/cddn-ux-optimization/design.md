# Design: cddn-ux-optimization

> 對應 spec-delta.md 的技術方案。以主題群給方法,提議 execution plan 的里程碑結構,列受影響組件(源出 codebase-map-cddn.md)、風險、verify-oracle 策略。此為 large lane 的 specify 產物,面對 spec 人 gate。

## Approach(chosen)— 依主題群

### 群 A:資料安全(T3)— 最高優先,先做
**R-04 autosave 樂觀鎖**:後端 PATCH `/notes/:id` 加 `expectedUpdatedAt` 參數,與文件現值比對不符回 409;前端 SaveStatus enum 擴充 `conflict` 態。這是唯一不可逆損失,建於既有 autosave 快照清空模式(WW-14)之上——快照模式已保護 in-flight 編輯,樂觀鎖補上跨分頁維度。跨前後端,判斷密集(衝突語義 + UI 復原策略)→ opus。

### 群 B:版本歷史情境補齊(T1)
**R-01/R-02/R-12(時間軸子項)**:三者為接線非重寫——取消 `side-panel.tsx:280-282` 註解接回既有 `VersionTimeline`;還原路徑插入既有 ConfirmDialog(WW-2);時間軸硬編字串換 next-intl key(多數已存 zh-Hant.json)。全 S 級。條件於 OQ-3(是否本輪恢復)。

### 群 C:回收站規格落差(T2)
**R-03**:純既有 API 接線——Dashboard 加回收站入口(頁面或分頁)呼叫既有 `GET /notes/trash`;刪除後 toast 含「復原」呼叫既有 `restoreNote`。零後端改動。effort M(UI + toast 狀態)。

### 群 D:效能工程(T4/T5/T14/T10)
- **R-05 搜尋 text index**:`NoteSchema.index({title:'text'})` + `$text` 查詢取代 `$regex`。結構由 e2e 驗證,<300ms 達標由 UAT 實測。
- **R-06 debounce**、**R-17 gzip**、**R-18 字體/docker**:單行/少行速贏,先做。
- **R-07 首載並行**:前端 `Promise.all([fetchNote, fetchMe])` 或後端 `GET /notes/:id` embed divinationProfile(note 已有 targetUserId)。
- **R-08 configTree 預載 + 版本解耦**:configTree 移至 app 層預載或後端 60s TTL cache;autosave 與版本 commit 解耦(每 N 次 save 或後端事件觸發 commit),打斷 `use-workbench.ts:112` 的雙請求耦合。
- **T14 版本重建**:`compareVersions` 兩次 `reconstructState` 合併共享 snapshot query(併入 R-08 群的後端優化)。

### 群 E:韌性 + ASR 體驗(T11/T7)
- **R-09 SSE abort**:`apiStream` 加 `AbortSignal`,`use-chat` 設 30s timeout→abort→error 態。不破壞漸進渲染(WW-11)。速贏。
- **R-10 store per-instance**、**R-11 tab 不斷錄音**:store 改 useRef/Map;側欄 tab 內容改「隱藏而非卸載」或提升錄音狀態至 workbench 層。R-10 優先序繫 OQ-2。

### 群 F:UI 主題一致性 + 導航(T8/T13)
- **R-19 token 語義色**:新增 `--note-type-single/destiny-{bg,text,ring}` 與沿用 `--danger` 系列,取代 `workbench-header.tsx`/`profile-settings.tsx` 硬編色。只擴充 token,不動三主題主幹(WW-1)。
- **R-20 登入 redirect + tab disabled 態**:AuthGuard 記 redirect query,登入後導回;flag 關的 tab 改 disabled 態。

### 群 G:a11y 契約(T6)— 條件於 OQ-1
- **R-13 表單**(useId + aria-describedby/aria-invalid)、**R-14 modal focus trap**、**R-15 APG tabs + live-region**:三者惠及全體鍵盤/讀屏使用者,S~M 級,不破壞既有 KeyboardSensor(WW-10)與 modal 語意骨架(WW-16)。
- **R-16 Konva 鍵盤替代**:L 級大工程,**建議 v2**。

### park(不入本輪)
T9 標註+術語(R-16 以外,建議 v2,OQ-5)、F-14 空白態插畫(純美化非摩擦)、numerology 功能擴大(僅 R-21 修導航)。

## Alternatives rejected(一行 + why)

- 逐 lens 發現(60+)各寫需求 → plan 膨脹且同根因重複計(D-8/D-9 已否決)。
- 代 PO 決 5 個 open question → 違 forge-discover 紀律且五問皆牽動 scope(D-10 改為建議預設 + conditional)。
- 把效能量化目標寫成單元 test 斷言 → mongo-memory-server 延遲不代表生產,產生綠燈假象(D-16)。
- 直接改寫 CDDN-SPEC.md 對齊現況 → 越權且違 scope-guard(D-15,改記為建議)。
- 純照 severity 混排里程碑 → 資料安全與效能交錯,人 gate 節奏亂(D-13,改資料安全先於效能)。
- T2 回收站列 P2 → 低估資料損失風險,三 lens 收斂 severity 不宜降(D-11,列 P1)。
- 一次性補完標註+術語死功能 → L 級新功能建設,越「修復已審計摩擦」的 scope(v2)。

## 提議里程碑結構(交 task-planner;每里程碑跑 medium pipeline)

| 里程碑 | 內容 | 需求 | 排序理由 | gate 節奏 |
|--------|------|------|---------|-----------|
| **M1 速贏批** | gzip、i18n 碎片、搜尋 debounce、SSE abort、ASR base64/enum、字體 preload | R-06 R-09 R-12 R-17 R-18(+R-07 若判 S) | 全外部-oracle 密集低風險改動,建立動能;適合 build/verify overnight | 1 人 gate(批次 UAT) |
| **M2 資料安全 + 核心 UX** | autosave 樂觀鎖、回收站、版本歷史恢復 | R-04 R-01 R-02 R-03 | 資料安全(不可逆)最先;每項高風險逐個人 gate | 逐需求人 gate |
| **M3 效能工程** | 搜尋 text index、首載並行、configTree/版本解耦、ASR store per-inst、token 化、導航 | R-05 R-07 R-08 R-10 R-11 R-19 R-20 | 資料安全落定後的效能與體驗投資;量化目標 UAT 量測 | 人 gate(含效能量測) |
| **M4 a11y 契約** `[cond OQ-1]` | 表單、modal focus、APG tabs+live-region | R-13 R-14 R-15 | 依 OQ-1 裁決展開,置末使其 gate 不阻塞前三里程碑;R-16 Konva→v2 | 人 gate |

M1 先行原則:低風險高回報建立團隊動能且 overnight 安全(CLAUDE.md:overnight 僅限 build/verify)。M2 前必須有 OQ-3 裁決(版本歷史是否恢復);M4 前必須有 OQ-1 裁決。R-21(numerology,OQ-4)可掛 M3 或 M1 尾;R-10(OQ-2)掛 M3。

## Affected components(源出 codebase-map-cddn.md)

**前端(packages/frontend/src)**:
- `features/version-history/`(VersionTimeline)、`features/workbench/components/side-panel.tsx`(tab 恢復,R-01/R-02/R-11)
- `features/dashboard/components/dashboard-view.tsx` + `hooks/use-notes.ts`(回收站/debounce,R-03/R-06)
- `features/workbench/hooks/use-workbench.ts`(SaveStatus conflict 態,R-04;autosave/version 解耦,R-08)— **注意 workbench-layout.tsx 428 行無測試(danger zone)**
- `lib/api-stream.ts` + `features/prompts/.../use-chat.ts`(SSE abort,R-09)
- `features/asr/hooks/use-transcription.ts`(store per-inst + base64,R-10/R-12)
- `features/settings/components/profile-settings.tsx`(token 化,R-19)— **603 行最大檔無測試(danger zone,最高風險)**
- `features/workbench/components/workbench-header.tsx`(note-type token,R-19;mobile save status,R-11)
- `features/auth/.../auth-guard.tsx` + `login-form.tsx`(redirect,R-20)
- `components/ui/modal.tsx`、`components/ui/input.tsx`(focus trap + 表單 a11y,R-13/R-14)
- `app/layout.tsx`(字體 preload,R-18);`messages/zh-Hant.json`(i18n key,R-12)

**後端(packages/backend/src)**:
- `notes/notes.service.ts` + `notes/schemas/note.schema.ts`(text index,R-05;expectedUpdatedAt 409,R-04)
- `notes/notes.controller.ts`(embed divinationProfile 選項,R-07)
- `versioning/versioning.service.ts`(共享 snapshot query,R-08)— **318 行,line 178 parallel fetch(danger zone)**
- `config-items/config-items.service.ts`(TTL cache,R-08)

**基礎設施**:`nginx/nginx.conf`(gzip,R-17);`docker-compose.prod.yml`(resource limits,R-18);`app.module.ts`(Mongoose maxPoolSize,R-18)。

## Risks & mitigations

| 風險 | 緩解 |
|------|------|
| danger-zone 大檔無測試(profile-settings 603、workbench-layout 428、versioning 318)改動易回歸 | test-engineer 對觸及的 danger-zone 先補 RED 特徵化測試;改動最小化;code-reviewer opus 審 diff-vs-spec |
| WORKS-WELL 17 資產回歸(尤其 token 主幹、SaveStatus 四態、Konva 正確模式) | 每需求已標保留註記;M1/M2 verify 對照保留清單;token 只新增不改主幹 |
| 效能量化目標(<300ms/<500ms/<2s)靜態改動無法由單元 oracle 證明 | 明標 UAT/manual(D-16),不虛報單元涵蓋;M3 gate 含實測 |
| OQ 未裁決即動 conditional 需求 | conditional 需求 gate 前不定案;M2 需 OQ-3、M4 需 OQ-1 前置裁決 |
| framer-motion chunk 隔離未驗證(R-18 相關) | 需 `next build --analyze` 確認 chunk 歸屬,列 M1 驗證步 |
| autosave/version 解耦改動版本累積語義 | 後端 e2e 覆蓋版本序列;確認解耦不破壞 §8 每 20 版快照策略 |
| CDDN 是外部 monorepo,implementer 觸及 src 需在 cddn repo 操作 | 明確:本 Forge change 的 src 改動落在 `/Users/wow/wrk/side_proj/cddn`,非 forge-team-cc repo;dispatch 需帶 cddn 路徑 |

## Verify-oracle 策略(cddn 真實指令,源出 codebase-map)

| 需求類 | 外部 oracle(指令) | 涵蓋 |
|--------|-------------------|------|
| 前端行為/i18n/token/a11y 屬性 | `npm run test -w packages/frontend`(Vitest)+ `npm run type-check -w packages/frontend` | R-01/02/03/06/09/10/11/12/13/14/15/19/20/21 結構 |
| 後端契約(text index/409/版本解耦) | `npm run test -w packages/backend`(Jest unit)+ `npm run test:e2e -w packages/backend`(supertest+mongo-memory-server) | R-04/05/07/08 契約 |
| 基礎設施(gzip/字體/docker) | `npm run build` + `curl -I`(Content-Encoding)+ head preload link 檢查 | R-17/18 |
| 全域 | `npm run lint`、`npm run build` | 全部 |
| 效能量化 SLA `[oracle: UAT]` | 手動量測(1000 筆資料、build 產物、真實環境) | R-05/07/08 的 <300ms/<3s/<500ms |
| a11y 實測 `[oracle: UAT]` | 讀屏 / axe(Vitest 只證屬性存在) | R-13/14/15 的實際 AT 體驗 |

EC-3 遵循:結構性驗收由單元/e2e oracle 涵蓋;量化與 AT 實測明標 UAT,不宣稱未跑的 oracle。每 medium pipeline(每里程碑)保留至少一外部 oracle + code-reviewer + 人 gate。

## ADR-lite(同步 append 至 .forge/knowledge/decisions.md)

- [D-20260709-1] 需求以 14 收斂主題為組織單位,一主題可拆多需求 | 每 MUST 需獨立可測、同根因彙整避免重複計 | 逐 lens 發現各寫需求(plan 膨脹)、嚴格一主題一需求(版本歷史三缺口無法分別驗收)
- [D-20260709-2] 5 個 PO open question 保留為 gate 問題 + 建議預設,依賴需求標 conditional | forge-discover 禁 silently resolve,anti-sycophancy 要求給立場 | 代 PO 拍板(違紀律)、只列問題不給建議(PO 缺決策依據)
- [D-20260709-3] 里程碑排序 M1 速贏→M2 資料安全+核心 UX→M3 效能→M4 a11y | 資料安全不可逆須最先、速贏低風險建動能、a11y 依 OQ-1 置末不阻塞 | 純 severity 混排(gate 節奏亂)、效能先於資料安全(靜默資料互蓋不可忍)
- [D-20260709-4] 每需求標 complexity{S|M|L}+suggested-model{haiku|sonnet|opus} 供 task-planner 路由 | owner 依複雜度分派模型(承 D-20260709 phase-1 D-5)、需求層預標省重判 | 不標全交 planner(重複判斷)、全 opus(成本×N 無品質增益)
- [D-20260709-5] 效能量化目標標 UAT/manual,不寫成單元 test 斷言 | EC-3 不宣稱未跑 oracle、mongo-memory-server 延遲不代表生產 | 把 SLA 寫成單元斷言(綠燈假象)
- [D-20260709-6] CDDN-SPEC 落差記為 design 建議,本輪不改寫 cddn living spec | scope-guard 明列改寫 out of scope、非本 change 所有 | 直接改 CDDN-SPEC 對齊現況(越權)、完全不記落差(喪失回饋)
- [D-20260709-7] T2 回收站列 P1 定位為規格落差補齊非新功能 | CDDN-SPEC §2.1 已承諾+後端 API 齊備+誤刪不可逆是資料風險 | 列 P2(低估資料損失、三 lens 收斂 severity 不宜降)

## 建議 cddn 團隊更新 CDDN-SPEC(本輪不執行,僅回饋)

- §2.6「筆記分享 MVP 不實作」已過時:KU-3 裁決分享為完整實作(前端 UI + 公開頁 + 404/410 錯誤態),spec 應更新為已實作。
- §2.2「自由標註」與 §9.4「divination-term」:資料層/extension 完整但 UI 零入口,spec 應標記實作狀態(建議 v2 補 UI)。
- §14 效能目標未含「多分頁併發寫入」防護要求:建議增列樂觀鎖/衝突偵測為資料完整性需求(對應本輪 R-04)。
