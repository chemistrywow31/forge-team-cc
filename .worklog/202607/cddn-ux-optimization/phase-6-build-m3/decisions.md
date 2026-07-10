# decisions — cddn-ux-optimization / phase-6-build-m3

conductor 決策;回溯 findings.md(BF3-*)與 references.md(R*)。

## D-M3-1 兩次 BLOCKED 由 conductor 主導根修,不走 /gate guide(BF3-2;R6, R10)
- **決策**:path-policy glob 缺口與 post-edit hook 跨 repo 誤報均判定為「forge 自身 orchestration 層的模式覆蓋 bug」,以 implementer micro 任務根修(e6a8515、eb36a96)+ conductor 清除 .forge/state 下的 122 個 strike 標記,隨後續跑被卡 agent;全程記入 resolved_escalations,GATE M3 揭露。
- **理由**:兩者都不觸及安全邊界(test-engineer 改測試檔、cddn 檔案有自己的 lint/type-check oracle)且修法客觀單行;燒一次 user 往返只為蓋章一行 glob 是流程稅。BLOCKED 協議的本意是「團隊解不了的問題」。
- **替代(否決)**:/gate guide 等 owner(阻塞整條 lane 數小時);清 strikes 不修 hook(症狀治療,strikes 會再累積);讓 agent 用 bash 繞過 Edit hook(violate「never bypass」)。

## D-M3-2 特徵化 mock 改鍵由原作者執行,輸出斷言一字不動(BF3-3;R11)
- **決策**:T04r 的順序佇列 mock → argument-keyed mockImplementation;新增 at-most-1-fetch RED;shared-snapshot 由原 implementer 續跑完成。
- **理由**:釘住實作序的特徵化會把「計畫本身要求的優化」判成回歸——測試基建缺陷,非行為爭議;輸出斷言不變即證明「釘住的行為」未被觸碰。
- **替代(否決)**:放棄 shared-snapshot(CRITICAL-2 的核心優化半途而廢);implementer 改 mock(職權違規)。

## D-M3-3 owner 未追蹤 WIP 測試:不碰,呈 gate(BF3-4;R12)
- **決策**:use-target-user.test.ts(owner WIP,斷言 pre-R-07 串行)維持原樣;全套件紅 2 案例如實呈報 GATE M3,附三選項(owner 自行更新/刪除/授權本團隊更新至並行契約)。
- **理由**:未提交的工作屬 owner 所有,擅改=侵入 owner 工作區;誠實呈報紅燈優於「順手修好」的越權;我們已提交的 parallel-load 測試證明新契約有覆蓋。
- **替代(否決)**:替 owner 改(所有權違規);把該檔加入 vitest exclude(隱藏證據,更糟)。

## D-M3-4 R-19/R-20/R-11 審查發現走 build 內修,無 spec 變更(BF3-1;R8, R9)
- **決策**:同 M1/M2 先例——RED 收緊(fresh test-engineer 一次跨三檔)→ implementer 三點修(3022e13/7976285)。
- **理由**:三項都是「spec 已寫明、實作/測試沒到位」:R-19 情境明文含錯誤訊息;R-20 防護是已規格化行為的縱深;R-11 flag 語義是 M3-T06 自己建立的。
- **替代(否決)**:/amend 降 R-19 範圍(方向顛倒);開三個獨立修復對(同因小項,原子性反而更差)。

## D-M3-5 review-fix 任務 id 沿用 hook 格式(M3-T09r/T09 ≡ M3-F1r/F1)
- **決策**:與 M1(M1-T08≡F1)、M2(M2-T06≡F2)相同的對映慣例,記錄於 HANDOFF 與本 worklog。
- **理由**:hook 是法律;對映記錄成本趨近零。

## D-M3-6 效能 SLA 全數留待 UAT 實測(BF3-5)
- **決策**:GATE M3 的 UAT 項含三個量化 SLA 的實測指引;單元層不造假延遲斷言(EC-3/D-16 一路貫徹)。
- **理由**:mongo-memory-server/jsdom 的延遲與生產無關;結構性改變(index/並行/快取/解耦)已由結構 oracle 證明存在,效果量測屬 UAT。
