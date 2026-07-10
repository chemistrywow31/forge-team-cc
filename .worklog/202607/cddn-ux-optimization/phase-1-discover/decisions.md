# decisions — cddn-ux-optimization / phase-1-discover

每項決策附理由、被否決的替代方案、以及 findings/references 回溯。

## D-1 Lane 判定:large

- **決策**:本 change 走 large lane(里程碑制,每個里程碑跑 medium pipeline)。
- **理由**:4 維度審查外部 monorepo + 執行計劃 + 多里程碑執行,>1d(R-U1);「不確定時選較重的 lane」(CLAUDE.md lanes)。
- **替代方案(否決)**:medium — 單一 pipeline 無法容納「評估→計劃→分批執行」的多里程碑結構。
- **回溯**:R-U1、R-P1。

## D-2 u-team 以「章程 lens」方式參與,不以原生 team 執行

- **決策**:u-team 角色由 general-purpose subagent 以路徑載入章程扮演(scenario-strategist、product-flow-architect、interaction+visual、usability-critic、feasibility-reviewer);synthesis 由 Forge spec-analyst 載入 u-team delivery-synthesis skill 執行。
- **理由**:u-team CLAUDE.md 明示其 Claude tree 為 reference-only mirror、非可執行 Claude Code team(R-T2);其 agent 檔無 model frontmatter、無 entry skill。Codex 原生執行(其唯一可執行面)超出本 Forge session 的 dispatch 紀律與狀態管理。章程 lens 保留 u-team 方法論(audit 路徑、six-field report、evidence slots、severity 規範)且完全在 Forge 管控內。
- **替代方案(否決)**:(a) 起 Codex session 跑 u-team — 狀態/gate/worklog 割裂,跨 runtime 不可審計;(b) 忽略 u-team 只用 Forge 角色 — 違反 owner 指示(R-U1)且喪失 UX 專業框架。
- **回溯**:R-U1、R-T1、R-T2、R-T3、R-T4。

## D-3 本輪為靜態程式碼審計,不啟動應用

- **決策**:所有 lens READ-ONLY、不 install/build/run;實機/截圖驗證延後到 UAT 或 build 階段的 verify。
- **理由**:cddn node_modules 為 2 月狀態、.env 含外部服務(Mongo/MinIO/Azure/OpenAI),啟動有副作用與環境風險;靜態審計已能裁決 7 個 KU 中的 5 個。殘餘視覺類未知(KU-1 實機、KU-2 截圖、對比度實測)明確記錄於各 lens RISKS 段,留給 UAT。
- **替代方案(否決)**:docker compose up 實跑 + 截圖 — 環境副作用不可控,且 conductor 無法在 discover 階段承擔外部服務憑證風險。
- **回溯**:R-C4、R-F3..R-F7(RISKS 段)、R-P5。

## D-4 Lens 切分:4 個 owner 維度 → 6 個 dispatch

- **決策**:audit charter(先行)+ L1 使用流程 / L2 UI 介面 / L3 操作體驗(a11y)/ L4 前端可行性(感知效能+widget 風險)/ L5 效能工程(bundle/後端/部署)。
- **理由**:owner 的 4 維度中「效能」橫跨 u-team 能力邊界(u-team 明示不擁有 backend/infra,R-T1 Scope)——故拆 L4(u-team 視角的感知效能)與 L5(Forge 視角的工程效能);audit charter 先行是 u-team audit 路徑的前置條件(「PFA 與 Critic 在 audit charter 存在後方可平行」,R-T1 Parallelism)。
- **替代方案(否決)**:(a) 4 lens 一對一對映 4 維度 — 效能維度會塞爆單一 dispatch 且混淆 u-team 界線;(b) 單一大 audit dispatch — 違反 context 隔離,單 agent 無法在一個 context 內覆蓋 17 路由×4 維度。
- **回溯**:R-U1、R-T1、R-F2。

## D-5 模型路由(本 phase)

- **決策**:mapper=sonnet(roster 預設)、charter=sonnet、L1=opus、L3=opus、L2/L4/L5=sonnet、synthesis(spec-analyst)=opus。
- **理由**:owner 指示依複雜度分派模型(R-U1)。L1(全產品 IA 判斷)與 L3(severity 判定 × 使用者傷害權衡)是判斷密集型 → opus;L2/L4/L5 以程式碼盤點為主 → sonnet 足夠。
- **替代方案(否決)**:全 opus — 成本×5 而盤點型 lens 無對應品質增益;全 sonnet — 判斷型 lens 的 severity 校準風險。
- **回溯**:R-U1、R-P1(roster 模型欄)。

## D-6 Findings 落檔程序

- **決策**:lens agent(general-purpose type)一律以 returned text 回報(cap 於 constraints 內明示提高),conductor 逐字落檔為 notes-*.md 加 attribution header;三件套由 conductor 彙整。
- **理由**:path-policy 對非 roster agent type 走 default deny(R-P5),lens 無法自行寫檔;dispatch-hygiene.md 的 Findings Persistence Procedure 正是為此設計(R-P2)。
- **替代方案(否決)**:開放 path-policy 給 general-purpose — 放寬安全邊界只為省 conductor 一步,不值。
- **回溯**:R-P2、R-P5。

## D-7 前一 change(litmus-impl-plan)保持 parked

- **決策**:litmus 完整 HANDOFF 封存至 `.forge/state/HANDOFF-litmus-impl-plan.json`,新 HANDOFF.json 以 `parked_changes` 指標保留其 UAT gate;其 gate 不因新 change 而跳過。
- **理由**:owner 明確下達新任務(R-U1);「never skip a gate」約束的是該 change 自身的推進,不阻止另開 change。單一 HANDOFF.json 仍是唯一 checkpoint(指標可尋回全部狀態)。
- **替代方案(否決)**:雙 HANDOFF 並列為兩個 active 檔 — 違反「HANDOFF.json 是 the checkpoint」的單一性。
- **回溯**:R-U1、R-P1(Operating Rule 7)。

## D-8 收斂主題 T1–T14 作為 spec-delta 的組織單位

- **決策**:spec-analyst 以 findings.md §1 的 14 個收斂主題(非 5 份 lens 的 60+ 原始發現)為單位撰寫 spec-delta 需求,並保留 findings.md §5 的 5 個 PO 裁決問題作為 gate 開放問題。
- **理由**:多 lens 收斂的主題可信度高於單一發現;60+ 原始發現直接展開會超出 plan context budget(EC-5);原始發現以 notes 檔路徑保留完整可回溯性。
- **替代方案(否決)**:逐發現撰寫 requirement — plan 膨脹且大量重複(同一根因多 lens 重複計)。
- **回溯**:R-F2..R-F7、findings.md §1/§5、R-P1(EC-5)。
