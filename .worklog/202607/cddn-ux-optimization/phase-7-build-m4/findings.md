# findings — cddn-ux-optimization / phase-7-build-m4

conductor 彙整;回溯 references.md R1–R11。

## BF4-1 三需求落地,a11y 契約(非畫布)閉合(R5, R6, R8, R9)
- R-13:Input 改 useId 穩定 id(中文 label 不再產生壞 slug)、錯誤以 aria-describedby+aria-invalid 關聯、role=alert 保留。
- R-14:Modal 開啟移焦、Tab/Shift-Tab 圈內循環(每次 keydown 重算 focusable 集合)、關閉還焦(document.contains 防護);Esc/scroll-lock/reduced-motion 不動。
- R-15:側欄 tab 完整 APG(tablist/tab/tabpanel、aria-selected/controls、roving tabindex、方向鍵跳過 disabled)+ ASR 轉錄 role=log/aria-live=polite + AI 串流 role=status——審計 L3 的「aria-live=0、假 tabs、無 focus trap」三大系統性缺口全數關閉。

## BF4-2 兩個「測試相容性形狀」的實作決策被審查攔截並分別裁決(R8, R10, R11)
- modal 還焦 fallback(activeElement=body 時掃前一個 focusable):審查裁定 KEEP——非測試形狀,真實情境合理且有界。
- 巢狀 div[role=tab]>button(為同時滿足新舊測試查詢):審查認定真實 AT 反模式(內層具名 button 未隱藏 → 雙重曝露);conductor 推翻「等 UAT 聽測」的緩行建議,即修——guard 查詢 button→tab 遷移(token-only,意圖不變)+ 攤平為單一 button[role=tab]。iter-2 證實行為零變化。
- 含義:當「已知正確答案」存在時,把裁決推給 UAT 是浪費一輪往返;但攔截依賴審查逐行讀 DOM 結構 → retro。

## BF4-3 效能與 a11y 的 UAT 殘留(誠實清單)(R7)
單元層已證:結構、屬性、焦點行為、live region 存在。UAT 才能證:真實讀屏播報體驗(axe/VoiceOver)、對比度實測、鍵盤全流程手感。M4 gate 的 UAT 項如實列出,不宣稱已涵蓋。

## BF4-4 最終狀態(R5, R7, R9)
- cddn meet_ver_v2:M4 共 8 commits(7976285..cde03b8);全 change 累計 **66 個 cddn commits**(M1 12 + M2 14 + M3 22 + M4 8 + 基線後其他 10 個 registry/test 序列已含於各里程碑)——實際範圍 0eaad496..cde03b8。
- Oracle:前端 494/496(2 紅=owner WIP 舊行為斷言,U8 未結)+ type-check 0 + production build 0;後端 unit 36 + e2e 298 + type-check 0。
- 審查:iter-1 SHIP w/ med finding → 即修 → iter-2 SHIP,無殘留 med+。
- 19 個在範圍需求全數 shipped;v2 清單(R-16 Konva 鍵盤、T9 標註/術語)與 owner WIP 測試決策(U8)移交 ship-and-learn。
