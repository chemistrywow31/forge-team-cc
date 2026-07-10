# decisions — cddn-ux-optimization / phase-5-build-m2

conductor 決策;回溯 findings.md(BF2-*)與 references.md(R*)。

## D-M2-1 誠實測試修復走「原作者收緊斷言」而非 spec 流程(BF2-2;R8 F1)
- **決策**:TC-R03-03 重寫由 T05r 原作者(test-engineer)續跑執行,定性為 assertion-tightening,conductor 於 iter-1 審查記錄中明文授權;不開 /amend。
- **理由**:spec 情境未變(「刪除完成 → toast 復原」),變的是測試對情境的忠實度;收緊與「改測試湊綠」(NEVER 規則)方向相反;原作者最熟 mock 結構,續跑成本最低(dispatch-hygiene 窄例外:修自己剛交付的缺陷 artifact)。
- **替代(否決)**:fresh test-engineer(重建上下文無增益);spec-analyst 介入(無 spec 爭議);implementer 改測試(職權違規)。

## D-M2-2 F2+F5 合併修復、F4 條件執行(BF2-3, BF2-5;R8, R9)
- **決策**:一個 implementer 任務(M2-F2)同時解 toast 條件掛載、面板開啟 undo 可達、雙實例 refetch、orphan key 移除;key 正規化授權為「讀 mock 後自行判斷」,結果為證據充分的 SKIP。
- **理由**:四項同檔同因(dashboard-view/use-notes),拆開反而多次觸碰同檔違反原子性;正規化的正確性取決於 mock 形狀——把判斷點下放給讀得到證據的人,並要求記錄。
- **替代(否決)**:逐 finding 一 commit(同檔四改,revert 粒度反而更差);conductor 預裁正規化(我讀不到 mock,越權判斷)。

## D-M2-3 R-04 沿計畫雙 gate(BE/FE 分開),其餘需求單 gate(R1, R10)
- **決策**:M2 共 5 個需求 gate 照計畫執行,無合併。
- **理由**:資料安全鏈跨層,後端契約先過 gate 才讓前端接——若後端 409 語義被否決,前端工作全報廢;計畫的 gate 節奏是 plan-checker 8/8 通過的一部分,無新事證不改。
- **替代(否決)**:R-04 BE+FE 合一 gate(節省一次往返但引入報廢風險)。

## D-M2-4 面板開啟時 toast 照常顯示(推翻 T05 初版 UX 決策)(BF2-3;R9 F2)
- **決策**:undo toast 與面板狀態脫鉤(條件=剛刪除,而非面板關閉),同時刪除/還原都 refetch trash 實例。
- **理由**:T05 初版「面板開啟時抑制 toast」的前提是「面板已提供還原」——但實測 trash 列表不刷新,前提不成立;修 refetch 後前提雖成立,雙保險(toast+列表)的成本是零、漏掉 undo 的成本是資料操作挫折,取雙保險。
- **替代(否決)**:僅修 refetch 保留抑制(仍有 race:refetch 未回前 undo 無入口);僅顯示 toast 不修 refetch(面板顯示過期狀態)。

## D-M2-5 test-infra 缺陷修復程序標準化(BF2-4;R12)
- **決策**:測試檔的型別/import 缺陷一律回原作者續跑(同 M1 D-B6);且自 T05r 起 test-engineer dispatch 加入型別紀律條款(typed fixtures + verify 含 type-check)。
- **理由**:兩次實證缺陷集中在「測試檔自身品質」而 implementer 無權修;把 type-check 前移到 RED 任務的 verify,缺陷在源頭歸零(T05r/F2r 證實)。
- **替代(否決)**:放寬 implementer 可修測試 infra(侵蝕 NEVER 規則的邊界)。

## D-M2-6 遺留項路由(BF2-6)
- **決策**:trash 懶載入 + i18n mock 對照表化+key 正規化 → 記入 findings 遺留清單,不入 M2;TOCTOU CAS → 後端 follow-up(commit body 已載);對話框 focus trap → M4 R-14。
- **理由**:全部 low 且各有自然歸屬;M2 的 gate 已在資料安全與情境完整性上收斂,繼續擴 scope 違反里程碑紀律。
