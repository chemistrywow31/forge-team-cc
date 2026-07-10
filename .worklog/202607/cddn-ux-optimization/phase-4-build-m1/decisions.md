# decisions — cddn-ux-optimization / phase-4-build-m1

conductor 決策記錄;回溯 findings.md(BF-*)與 references.md(R*)。

## D-B1 T04 / T06 記 done-noop,不派實作(BF-1, BF-2;R7, R8)
- **決策**:R-06 與 R-21 經特徵化測試證明既有程式碼已滿足規格情境 → GREEN 任務不派工,記 SKIPPED-noop。
- **理由**:specs win + 外部 oracle 決定(EC-3):特徵化測試就是證據;疊第二層防抖/重複 gate 是 spec-theater,且 T06r 的 done-noop 條款計畫本身已預載。
- **替代(否決)**:照計畫派 GREEN(浪費 + 引入無意義程式碼);跳過測試直接 noop(喪失回歸防護與證據)。

## D-B2 T04r 初版錯誤 RED 由原作者續跑修正,非 fresh 重派(BF-2;R12)
- **決策**:用 SendMessage 讓同一 test-engineer 修正自己剛交付的測試(310ms 間隔 → 快打情境)。
- **理由**:dispatch-hygiene 窄例外的字面情境——「修復該 agent 自己剛回傳的輸出、同 phase 同 scope」;fresh 重派需重讀全部上下文,成本高於續跑且無品質增益。
- **替代(否決)**:fresh test-engineer(上下文重建成本);conductor 直接改測試(違反 conductor never edits source)。

## D-B3 Review 判定項走 build 內小修,不開 /amend(BF-3, BF-4;R10, R11)
- **決策**:iter-1 的 F1(preload)、F2(殘留碎片)、F3(idle)以 F1r/F1 修復對解決,spec 原文不動。
- **理由**:F2/F3 補齊後 R-12 以原文滿足(全稱命題閉合)——修 code 比修 spec 誠實;F1 經實證可字面達成(build 綠 + preload 檔),amendment 失去必要性。/amend 保留給「spec 本身錯誤或不可達」的情況。
- **替代(否決)**:amend R-12 範圍至列舉行(把 MUST 降格遷就實作,方向顛倒);amend R-18 接受 CJK 裁定(F1 實證推翻了不可達前提)。

## D-B4 修復任務 id 對映記錄(R13)
- **決策**:commit-msg hook 強制 M#-T## → F1r/F1 在 commit 標為 M1-T08r/T08;HANDOFF 與本 worklog 記錄雙向對映,M3-T08(不同里程碑)無衝突。
- **理由**:改 hook 或 amend 計畫 id 體系的成本 > 一條對映記錄;gate 追溯性由 HANDOFF 保證。
- **替代(否決)**:放寬 hook 格式(hooks are law,不因便利鬆綁)。

## D-B5 conductor 親跑累積 oracle(BF-7;R9)
- **決策**:T03 的 setup.ts 全域 mock 變更後、及 M1 收尾時,conductor 直接跑全套件(429→438 全綠)。
- **理由**:單任務 verify 只掃任務範圍;全域測試基建變更的爆炸半徑是全套件,只有全跑才能證明無回歸;跑 oracle 是驗證而非實作,不違反 conductor never implements。
- **替代(否決)**:信任單檔 verify(432 個未跑測試的回歸風險);再派一個 agent 跑(多一層轉述,oracle 輸出反而間接)。

## D-B6 斷線續跑標準化(BF-6;R12)
- **決策**:「分析完成、行動未執行即結束」的 subagent 一律 SendMessage 續跑(帶明確剩餘步驟清單),不重派、不升級 debugger。
- **理由**:兩次實證一次恢復;fresh 重派丟棄已完成的正確分析;debugger 是為「同一問題三次失敗」設計,不是為 harness 偶發。
- **替代(否決)**:視為失敗計入 3-strike(錯誤歸因——不是 hypothesis 失敗)。
