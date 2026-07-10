# findings — cddn-ux-optimization / phase-1-discover

彙整 6 個 lens dispatch(audit charter + L1–L5)的發現。本檔為 conductor 彙整索引:逐項發現的完整證據在 notes-lens-*.md(R-F2..R-F7),每項均回溯 references.md。

## 0. 審計框架(來源:R-F2 audit charter)

- 3 personas:P-A 命理師(主)、P-B 管理員、P-C 受分享者。
- 8 情境:S-1 Workbench 全流程、S-2 Dashboard(P1);S-3 Prompt、S-4 版本歷史、S-5 客戶管理(P2);S-6 認證、S-7 分享、S-8 命理計算器(P3)。
- 7 個 known-unknowns(KU-1..7);其中 5 個已由 lens 從程式碼裁決(見 §2),KU-1 部分解決,KU-6 仍待 PO。

## 1. 跨 lens 收斂主題(≥2 個 lens 獨立指出 → 可信度高)

| # | 主題 | 指出的 lens | 嚴重度共識 |
|---|------|------------|-----------|
| T1 | **版本歷史功能整體被隱藏且半成品**:Versions tab 被註解(side-panel.tsx:280-282)、VersionTimeline 硬編英文、restore 無確認框 | L1-F1, L2-F01/F02/F04, L3-F10 | CRITICAL |
| T2 | **回收站/還原無 UI**:後端 trash/restore API 齊備,前端零入口,誤刪不可自助復原 | L1-F2, L2-F03, L3-F3, L4-F9 | CRITICAL→HIGH |
| T3 | **資料安全:autosave 多分頁靜默互蓋**(無樂觀鎖/衝突偵測) | L4-F1(獨家但證據確鑿) | CRITICAL |
| T4 | **搜尋效能鏈**:後端 $regex 無 text index + 前端無 debounce(KU-5 裁決:後端 regex) | L4-F5/F6, L5-CRIT1 | CRITICAL(規模化後) |
| T5 | **Workbench 首載瀑布**:note→targetUser→configTree 串行 + config-items 後端 3-query + 無快取 | L4-F2, L5-HIGH3/HIGH4 | HIGH |
| T6 | **a11y 系統性缺席**:全站 aria-live=0、假 tabs、modal 無 focus trap、無 landmark/skip-link、Konva 畫布鍵盤/讀屏 100% 不可用 | L3-F1/F2/F4/F5/F6(系統性) | CRITICAL(若合規為目標) |
| T7 | **ASR 體驗群**:切 tab 卸載 RecordingPanel 靜默斷錄音(L3-F7)、原始 enum 狀態外洩(L2-F07, L3-F8)、base64 逐字元迴圈(L4-F4)、store singleton 跨分頁洩漏(L4-F7) | L2, L3, L4 | HIGH |
| T8 | **主題 token 繞過**:profile-settings/badge 硬編 bg-red-100 等,dark/mystic 主題下不可讀 | L2-F05/F06 | HIGH |
| T9 | **「已建成但無入口」的死功能**:annotation 資料層完整但零 UI(KU-7)、DivinationTerm extension 完整但工具列無按鈕(KU-4) | L1-F3, L4-F8; L2-F08 | HIGH |
| T10 | **部署層速贏**:nginx 無 gzip(>3MB 未壓縮 JS)、字體 preload:false、docker 無 resource limits | L5-HIGH1/MED2/MED3 | HIGH(gzip 單行改動) |
| T11 | **SSE 韌性**:AI 串流無 AbortController/timeout,後端掛住則 UI 永久鎖死 | L4-F3 | HIGH |
| T12 | **i18n 硬編英文碎片**:version-timeline、ASR states、Tiptap 工具列 title | L2-F01/F07/F13, L3-F8 | MEDIUM(聚合後 HIGH) |
| T13 | **流程/導航**:登入不回原目標 URL(L1-F4)、workbench 失去全域導航(L1-F6)、feature-flag tab 靜默消失(L1-F5)、無麵包屑(L1-F7) | L1 | HIGH→MEDIUM |
| T14 | **版本重建後端成本**:patch 鏈重建 3-4 queries/次 + autosave 每次雙請求(save+version commit) | L5-CRIT2/HIGH5 | HIGH |

## 2. Known-Unknowns 裁決結果(來源:各 lens KU 段)

| KU | 裁決 | 證據 |
|----|------|------|
| KU-1 行動裝置行為 | **部分解決**:responsive 已實作(<1024px 三欄→tab、touch 手勢、safe-area)。「行動是否為正式支援目標」仍待 PO | L4 WORKS-WELL-1 |
| KU-2 ASR↔Canvas 空間關係 | **解決**:desktop 三欄並排零整合(靠眼球移動);mobile 完全不可同屏 | L2 KU-2 段 |
| KU-3 分享完整度 | **解決:完整實作非骨架**(前端 UI + 公開頁 + 404/410 錯誤態);backend e2e 覆蓋待確認 | L1-B, L4-F10 |
| KU-4 DivinationTerm | **解決:extension 完整、UI 入口零**(死功能);title 屬性 tooltip 對 touch 不可用 | L2 KU-4 段 |
| KU-5 搜尋實作 | **解決:後端 MongoDB $regex,無 text index** | L4-F5, L5-CRIT1 |
| KU-6 numerology-test 定位 | **未解決,待 PO**:master-only 入口與「計算器」定位矛盾(L1-F9) | L1-F9 |
| KU-7 自由標註 | **解決:store/undo/serialize 全備,繪製 UI 與工具列完全缺席** | L1-B, L4-F8 |

## 3. 各 lens 獨立發現索引(完整表在各 notes 檔)

- L1 使用流程(R-F3):F1–F10(2 CRITICAL / 3 HIGH / 3 MEDIUM / 2 LOW)+ 6 項 WORKS WELL
- L2 UI 介面(R-F4):F-01–F-14(2 CRITICAL / 6 HIGH / 4 MEDIUM / 2 LOW)+ 5 項 WORKS WELL
- L3 操作體驗(R-F5):F-1–F-12(2 CRITICAL / 4 HIGH / 4 MEDIUM / 2 LOW)+ per-widget 鍵盤判定表 + 5 項 WORKS WELL
- L4 前端可行性(R-F6):F-1–F-10(1 CRITICAL / 3 HIGH / 4 MEDIUM / 2 LOW)+ 5 項 WORKS WELL;整體判定 REVISE
- L5 效能工程(R-F7):CRITICAL×2 / HIGH×5 / MEDIUM×3 + 7 項 WORKS WELL

去重註記:T1/T2/T9 為多 lens 重複發現,計數時以主題計;L2-F03≡L1-F2≡L3-F3≡L4-F9;L2-F07≡L3-F8;L4-F2≡L5-HIGH3(同一瀑布,前後端兩視角);L4-F5≡L5-CRIT1。

## 4. 正面資產(優化時必須保留,來源:各 lens WORKS WELL)

三主題 token 系統、ConfirmDialog 模式、SaveStatus 四態、Konva dynamic import + memo + 精確 selector、版本複合 index、jsPDF 動態載入、nginx immutable cache、reduced-motion、44px 觸控目標、dnd-kit 三 sensor、SSE 漸進渲染、結構化 ApiError code、觸控手勢/safe-area、autosave 快照清空模式、公開分享錯誤態文案。

## 5. 待 PO 裁決(將於 spec gate 呈交)

1. WCAG 2.2 AA 是否為合規目標?(決定 T6 的嚴重度與工作量;L3-F1 Konva 鍵盤替代是大工程)
2. 行動裝置是否為正式支援目標?(KU-1;影響 T7 mobile 相關項優先序)
3. 版本歷史 tab 被註解是「未完成即隱藏」還是「暫時停用」?本輪是否恢復?(T1)
4. numerology-test 頁的定位與可見性?(KU-6)
5. 自由標註(SPEC §2.2)與 DivinationTerm 是否納入本輪補完,或標記 v2?(T9)
