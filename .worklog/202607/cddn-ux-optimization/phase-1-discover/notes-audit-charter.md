# notes-audit-charter — CDDN 優化審計憲章

> Attribution: authored by u-team Scenario Strategist lens (general-purpose subagent, model sonnet,
> agentId a706a69f5d3a2af0a), dispatched by conductor 2026-07-09, change cddn-ux-optimization
> phase-1-discover. Persisted verbatim by conductor per dispatch-hygiene.md (subagents cannot
> write findings files). Inputs: scenario-strategist charter + scenario-to-flow-blueprinting skill
> (u-team), codebase-map-cddn.md, CDDN-SPEC.md, README.md.

**STATUS:** DONE

**CONCLUSIONS — CDDN 優化審計憲章**

---

## 一、主要使用者 Persona 與目標

**P-A：命理師／卜卦執行者（主要）**
- 目標：在一次諮詢會話中完成「排盤 → 語音口述 → AI 分析 → 儲存版本」的完整循環，結果可回溯、可分享給客戶。
- 來源：CDDN-SPEC §1（「輔助使用者進行深度的解卦復盤與思維遞進」）；README §Usage Guide（Workbench 三區域描述）。

**P-B：系統管理員／master 使用者（次要）**
- 目標：管理使用者帳號、功能旗標、備份匯入匯出、Config Items（療癒項目）種子資料。
- 來源：codebase-map `/system-settings`、`/users` 路由；README 部署章節；`scripts/seed-meet1350-config.ts`。

**P-C：受邀客戶／公開連結瀏覽者（邊緣）**
- 目標：透過分享連結或「共享筆記」檢視占卜結果，無需登入。
- 來源：codebase-map `(public)/share/[token]`；CDDN-SPEC §2.6（`sharedWith` 欄位已保留）。

---

## 二、核心任務情境（P1/P2/P3 優先序）

### P1 — 必審（使用者價值最高、失敗影響最直接）

**S-1：Workbench 占卜作業全流程**
- 觸發：從 Dashboard 開啟或新建筆記
- 步驟：進入 Workbench → 排列棋子（吸附、堆疊）→ 新增 Note Block → 富文本記錄 → 啟動 ASR 語音轉錄 → 選用 Prompt 執行 AI 分析 → 儲存（版本 commit）
- 四維審計重點：
  - 使用流程：三區域（Canvas / 富文本 / 側欄）切換是否流暢、無迷失感
  - UI：棋子可視性、十字吸附反饋、堆疊提示清晰度
  - 操作體驗：拖曳精準度、ASR 啟動延遲、無鍵盤可及性測試（ASR Tab 操作）
  - 效能：Canvas 32 棋子 60 FPS、版本重建 <500ms、ASR 首字延遲

**S-2：Dashboard 筆記導航與管理**
- 步驟：登入 → Dashboard 列表/卡片切換 → 搜尋 → 刪除（軟刪除）→ 回收站還原
- 四維審計重點：
  - 使用流程：空白態（無筆記）引導是否存在
  - UI：卡片資訊密度、搜尋即時性
  - 操作體驗：刪除確認流程、還原入口可發現性
  - 效能：頁面載入 <2 秒、搜尋 1000 筆 <300ms

### P2 — 高價值（缺失影響留存）

**S-3：Prompt 模板建立與執行**
- 步驟：`/prompts` 建立模板 → 插入變數 token → 回到 Workbench 側欄 Prompts tab → 選用並執行 → 檢視 AI 回應
- 四維重點：變數 chip 插入互動、執行中狀態反饋、AI 回應排版可讀性、GPT-4o 延遲體感

**S-4：版本歷史瀏覽與還原**
- 步驟：Workbench 側欄 Versions tab → 時間軸瀏覽 → 點擊舊版本預覽 → 確認還原
- 四維重點：時間軸視覺清晰度、棋盤快照可讀性、還原確認流程、diff 重建效能

**S-5：客戶管理（Client Roster）**
- 步驟：`/clients` 建立客戶 → `/clients/[id]` 詳細頁 → 筆記連結至客戶
- 四維重點：建立流程欄位合理性、筆記關聯入口可發現性

### P3 — 基礎支撐（失敗阻擋入場）

**S-6：帳號註冊／登入（含 Google OAuth）**
- 步驟：首次訪問 → 重導登入 → 填寫表單 → JWT 取得 → 進入 Dashboard
- 四維重點：表單驗證錯誤訊息、Google OAuth callback 狀態顯示、Token 過期後靜默更新

**S-7：筆記分享（公開連結 + 內部共享）**
- 步驟：Workbench 或 `/shared` → 產生分享連結 → 以公開 URL 瀏覽
- 四維重點：分享入口位置、`/share/[token]` 無登入體驗、共享列表可管理性

**S-8：九宮數字命理計算器（`/numerology-test`）**
- 步驟：輸入出生資訊 → 計算 → 顯示盤面
- 四維重點：輸入驗證、結果可讀性（此頁面目前測試覆蓋為零）

---

## 三、每情境審計成功判準

| 情境 | 使用流程 | UI 介面 | 操作體驗（含無障礙） | 效能 |
|------|----------|---------|---------------------|------|
| S-1 Workbench | 三區域切換零迷失；每步驟有明確完成訊號 | 棋子符號與吸附指示器在 2x display 清晰可辨 | Tab 可觸達 ASR 控制；拖曳可鍵盤替代或說明 | Canvas 渲染 <16ms；ASR 首字 <3s；Commit <500ms |
| S-2 Dashboard | 空白態有 CTA；搜尋結果標示命中詞 | 列表/卡片切換即時；刪除操作有 Undo 或確認 | 刪除確認 focus trap 正確；鍵盤可開啟筆記 | 頁面載入 <2s；搜尋 <300ms |
| S-3 Prompt | 模板→執行路徑≤3步；變數插入有提示 | 變數 chip 顏色可區分；執行中有 spinner | 變數完成提示鍵盤可操作 | GPT-4o 回應串流有中間態；timeout 有錯誤訊息 |
| S-4 版本歷史 | 時間軸上下滾動不觸發頁面導航 | 目前版本在時間軸上有標記 | 版本還原需確認對話框且 focus 正確 | diff 重建（20 patches）<500ms |
| S-5 客戶管理 | 筆記連結客戶入口在 Workbench 可找到 | 客戶列表空白態有引導 | 刪除客戶是否影響已連結筆記需說明 | 列表載入 <200ms |
| S-6 帳號 | 登入後重導回原目標 URL | 表單錯誤訊息具體（非「發生錯誤」） | 表單欄位有 label 綁定；錯誤有 aria-live | Token 靜默刷新不閃爍重導 |
| S-7 分享 | 公開連結瀏覽無需任何操作（零登入摩擦） | 分享狀態（已分享/未分享）在 Workbench 可見 | 無障礙：分享連結可複製（鍵盤） | 公開頁面無需認證的冷啟動 <2s |
| S-8 命理計算 | 輸入→計算→結果單一頁面完成 | 結果盤面標示直覺 | 輸入欄位有正確 type 屬性 | 純前端計算應 <100ms |

---

## 四、審計範圍裁決（OUT of scope）

| 排除項目 | 理由 |
|----------|------|
| Config Items 樹狀管理（`/config`）| 管理員 P-B 功能，使用頻率極低，MVP 後再審 |
| 系統設定 / 功能旗標（`/system-settings`）| 純管理操作，非使用者價值核心 |
| 備份匯入匯出（`/api/backup`）| 維運工具，非使用流程範疇 |
| ASR WebSocket 底層延遲（Azure SDK 內部）| 外部服務 SLA，非 CDDN 可控範圍 |
| 程式碼品質 / 測試覆蓋率 | 屬 forge-review 職責，非 u-team 審計維度 |
| 多使用者即時協作（Y.js）| CDDN-SPEC §12 明確列為未來擴充 |
| `e2e/` 測試框架空目錄 | 開發流程問題，非 UX 審計項目 |

---

## 五、已知未解問題（Known-Unknowns）——鏡頭稽核者必須解決

| # | 問題 | 需要的證據 |
|---|------|-----------|
| KU-1 | Workbench 三區域在行動裝置（touch）的互動行為未知 | 需截圖或實機確認 viewport 斷點行為 |
| KU-2 | ASR 側欄轉錄文字與主畫布棋子的視覺關聯如何呈現（同時操作的空間感）| 需 Workbench 實際截圖 |
| KU-3 | 分享功能（`/shared`, `/share/[token]`）目前實作完整度——CDDN-SPEC §2.6 標記為「MVP 不實作」，但 codebase-map 顯示路由已存在 | 需確認路由是否真正可用或僅骨架 |
| KU-4 | 命理術語 Tooltip（`divination-term` TipTap 擴充）是否已實作並有內容 | 需確認 config-items 資料是否為 tooltip 來源 |
| KU-5 | Dashboard 搜尋的全文檢索目前是前端過濾或後端 MongoDB text index | 影響效能審計方向（CDDN-SPEC §2.1 vs codebase-map 的 backend GET /notes 查詢參數） |
| KU-6 | 九宮數字命理計算器（`/numerology-test`）是否為正式功能或實驗頁 | 無 CDDN-SPEC 對應章節；需 PO 確認審計是否涵蓋 |
| KU-7 | Workbench 的棋子「自由標註」（Layer 2：箭頭、圓圈）UI 是否已實作 | CDDN-SPEC §2.2 有需求；codebase-map 未見獨立 annotation 元件測試 |

---

**EVIDENCE（文件+章節引用）**
- CDDN-SPEC §1（產品願景/目標使用者）
- CDDN-SPEC §2.1–2.5（功能模組：Dashboard, Workbench, Prompt, 版本控制, 認證）
- CDDN-SPEC §12（未來擴充：分享/協作）
- CDDN-SPEC §14（效能目標量化值）
- README §Usage Guide（Workbench 三區域描述）
- README §部署（admin scripts 用途）
- codebase-map：路由清單（所有 App Router 頁面）、Feature slices 16 個、Danger Zones（大型無測試元件）
- codebase-map：Untested frontend features（asr, clients, canvas components）

**ARTIFACTS:** 無（全部以返回文字呈現）

**RISKS-UNKNOWNS:**
- KU-3（分享功能真實完整度）直接影響 S-7 是否列入 P2 或排除
- KU-1（行動裝置）若產品僅桌面使用，審計可縮減觸控操作維度——需 PO 確認目標裝置
- `full-board-preview.tsx`（591行無測試）、`workbench-layout.tsx`（428行無測試）是 S-1 審計的最高視覺風險區

**NEXT:** 將本憲章交給 Product Flow Architect 展開 S-1（Workbench 占卜全流程）的流程藍圖；同時請 PO 解答 KU-1、KU-3、KU-6 三項（影響審計範圍裁決）。

STATUS: DONE
