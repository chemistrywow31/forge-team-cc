# decisions — cddn-ux-optimization / phase-7-build-m4

conductor 決策;回溯 findings.md(BF4-*)與 references.md(R*)。

## D-M4-1 巢狀 tab 反模式即修,不等 UAT(BF4-2;R8, R9, R11)
- **決策**:推翻審查「ship 後 UAT 聽測再 fast-follow」的緩行路徑,立即以 M4-F1r/F1(commit 標 M4-T04r/T04)攤平。
- **理由**:APG 對「tab 內嵌互動元素」的立場是已知答案,UAT 聽測不會改變結論;修法(guard 遷移 + 攤平)審查自己已完整給定;M4 是最後里程碑,ship 後 fast-follow = 多一輪 gate 往返。
- **替代(否決)**:照審查緩行(把可判定問題外包給 UAT);aria-hidden 內層 button(治標,焦點語義仍混濁)。

## D-M4-2 guard 查詢遷移定性為語義收緊,依既有授權軌跡執行(BF4-2;R11)
- **決策**:9 個 getByRole('button',{name}) tab guard → getByRole('tab',{name}),accessible name 與周邊斷言不動,由 test-engineer 執行,conductor 於 iter-1 審查記錄中授權。
- **理由**:guard 的意圖是「名為 X 的 tab 可達/可用」——role token 隨 DOM 語義升級而遷移,意圖零漂移;與 D-M2-1(收緊非放寬)同軌。
- **替代(否決)**:保留 button 查詢(把測試綁死在反模式 DOM 上);spec-analyst 全程介入(無 spec 爭議,徒增往返)。

## D-M4-3 modal 還焦 fallback 依審查 KEEP,加註不加改(BF4-2;R10)
- **決策**:接受審查裁定(document.contains 防護、常見情境優於不還焦),不再派修。
- **理由**:audit-抓-smell → review-裁決 的分工正常運作;conductor 不因「感覺像測試形狀」推翻有證據的 KEEP。

## D-M4-4 U8(owner WIP 測試)維持未結,移交 ship-and-learn(BF4-4)
- **決策**:M3 gate 未附 U8 選項 → owner WIP 不動,494/496 如實呈報;ship-and-learn 清單再次呈交。
- **理由**:所有權邊界(D-M3-3)不因里程碑推進而鬆動;紅燈原因已完整記錄,無誤導風險。

## D-M4-5 M4 gate 的 UAT 範圍 = AT 實測 + 全 change 量化 SLA 匯總(BF4-3)
- **決策**:M4 gate 同時承載本里程碑的 AT/axe 項與 M1/M3 遺留的量化 SLA 實測(gzip curl、搜尋/首載/重建),作為 ship 前最後一次人工驗收。
- **理由**:M4 是最終里程碑,gate 後即 ship-and-learn;分散的 UAT 殘留在此收攏一次做完,避免 ship 後回頭補測。
