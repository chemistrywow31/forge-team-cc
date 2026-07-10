# findings — cddn-ux-optimization / phase-4-build-m1

conductor 彙整(build 過程事實與其含義);逐項回溯 references.md R1–R13。

## BF-1 兩項需求「早已實作」——審計誤報率的實證(R7, R8)
- R-06 搜尋 debounce:SearchBar 元件內建 debounceMs=300(R7),審計 lens L4-F6 看漏 UI 元件內部 → M1-T04 記 done-noop,以 GREEN 特徵化測試釘住既有行為。
- R-21 numerology 導航:app-shell 已由 minRole:'master' + visibleNavItems filter 正確閘控(R8)→ M1-T06 done-noop,同樣以特徵化測試釘住。
- 含義:19 需求中 2 項為審計誤報(~11%),但兩者都以「先寫測試證明」的程序攔截,零浪費實作;GREEN 特徵化測試本身有回歸防護價值。→ 移交 retro-analyst(見 decisions D-B2)。

## BF-2 T04r 初版 RED 是錯誤規格測試,被 conductor 攔截(R6: 5a4ba16→97adfd3)
初版用 310ms 間隔打字繞過既有防抖再斷言單次 fetch——任何 300ms 防抖設計下都不可能 GREEN;若照做,GREEN 任務會被迫疊第二層防抖(reward-hacking)。修正為規格情境特徵化(快打 5 字→恰 1 次 fetch)後對現行程式碼 GREEN,直接證明 BF-1 第一點。
- 含義:RED 測試自身也需要「為正確原因失敗且可誠實變綠」的審查;「先確認缺口存在再寫 RED」已作為 binding lesson 寫入後續 test-engineer dispatch。

## BF-3 R-18 字體 preload:從「技術性跳過」到「字面達成」(R6: 556bb43→f70eb3c;R10 F1;R11)
T02 的 haiku implementer 裁定 CJK 無法有效 preload 而跳過;code-review 指出 spec 情境(head 出現 preload link)其實可由 subsets:['latin']+preload:true 字面達成;F1 修復實證:build 綠 + `.p.woff2` preload 檔產出。誠實註記:latin-slice preload 對 zh-Hant 主體字型的 FOUT 改善有限(CJK 切片仍走 unicode-range 按需載入)——實際視覺效果列 UAT 觀察項,不宣稱已解。

## BF-4 R-12 的「全部使用者可見英文」與計畫列舉行的範圍落差(R10 F2)
計畫 T03 列舉行全部正確完成,但 spec 的 MUST 是全稱命題;審查掃出 3 個殘留碎片(audio/Text/Highlight)+ 1 個語意錯位(idle 顯示「已停止」)。以 build 內小修(F1r/F1)補齊,未動 spec。
- 含義:全稱式需求(「所有…」)在計畫階段應加「掃描步驟」而非只列舉已知點——移交 retro。

## BF-5 測試基建缺口的正確處理鏈(R6: ed55ed6→ab3f864→f70eb3c)
F1 implementer 發現 TC-R12-09 與 04/05 在 mock 缺 idle key 下互斥,拒改測試、回報 NEEDS_CONTEXT;conductor 路由 test-engineer 修自己的 mock(+1 行,無斷言弱化);implementer 再收尾。職權分離(implementer 永不碰測試)在壓力下守住,且各角色回報誠實。

## BF-6 Subagent 中途斷線模式(R12)
M1-T03(haiku)與 M1-T05(sonnet)各發生一次「分析完成、行動未執行即結束」;SendMessage 續跑皆一次恢復並正常收尾。與模型無關,屬 harness 偶發;續跑機制足以吸收,無需升級 debugger。

## BF-7 最終狀態(R6, R9, R11)
- cddn meet_ver_v2:12 commits(0eaad496..f70eb3c),全部可回溯到 M1 任務;untracked 髒檔零夾帶。
- Oracle:vitest 44 檔/438 tests 全綠(較基線 +6 檔/+9 tests:R-12×2、R-06、R-09、R-21、rich-text-editor 新檔);type-check/lint/build exit 0。
- 審查:iter-1 NEEDS_WORK(2 med JUDGMENT)→ 修復 → iter-2 SHIP。
- R-17 gzip 的 Content-Encoding 實測與 R-18 FOUT 視覺屬 [oracle: UAT],於 M1 batch UAT 執行。
