# findings — cddn-ux-optimization / phase-5-build-m2

conductor 彙整;回溯 references.md R1–R13。

## BF2-1 R-04 資料安全鏈雙層 SOUND(R5, R6, R8)
後端:epoch-ms 正規化比較、expectedUpdatedAt 剝除出 $set、無參數路徑位元組等同(合法儲存不誤彈、過期儲存不放行,e2e 證明 stale body 未落庫)。前端:noteUpdatedAtRef 在初載與 save-ack 前移;版本還原走 onNoteRefresh=refetch → 同一條 ref 前移路徑,無 stale-ref 路徑;conflict 態保留 pending(WW#14)。審查逐點裁定 SOUND。TOCTOU 多程序殘餘已記錄(CAS follow-up)。

## BF2-2 誠實測試失守一次,被全量審查攔截(R8 F1;de5362e/6259a32)
T05r 初版 toast 案例斷言「常駐 DOM 的文字存在」而非「刪除後出現」,且 restoreNote('') 空 id 也能過——RED→GREEN 順序本身無法攔截這種「測試与實作同向偏差」(兩者都以為 opacity 隱藏=有條件顯示)。攔截層是 milestone 全量 code-review 的逐行證據要求。修復:斷言收緊(初始不在 DOM、真實刪除流程、正確 id、面板開啟 undo 可達)→ 實作改條件掛載 + refetchTrash。
- 含義:RED-first 防「無測試」;誠實性防線在 review。兩層缺一不可 → retro。

## BF2-3 undo 可達性缺口是真 UX 缺陷(R8 F2;6259a32)
面板開啟時刪除 → toast 被抑制且 trash 列表不刷新 → undo 完全不可達。這是 lens 審計與 spec 情境都沒枚舉的邊界狀態,由 review 的狀態組合分析找到。修復後:toast 與面板狀態無關、刪除/還原雙向 refetch 兩個 hook 實例。

## BF2-4 型別紀律的學習曲線(R12)
T02r(unused import)、T04r(fixture 型別 ×2)兩次讓 type-check 非 0,各由原作者續跑修復;T05r dispatch 起明文加入「fixtures 滿足 shared types + typed vi.fn + verify 含 type-check」條款後,T05r/F2r 零型別缺陷。dispatch 條款的即時演化有效。

## BF2-5 i18n key 慣例裁決(R8 F4;R9)
T05 用中文字串當 key(回收站 等)配合「mock 回傳 key 原文」的測試基建;審查建議正規化,但 F2 implementer 以 mock 證據證明正規化會破壞文字查詢 → 跳過並記錄。正確的長期解是 mock 改為 key→zh 對照表(如 versions namespace 已做),屆時再正規化——列入 M3 或收尾時的 test-infra 小項,不阻塞。

## BF2-6 最終狀態(R5, R7, R9, R10)
- cddn meet_ver_v2:M2 共 14 commits(f70eb3c..6259a32),全部任務可回溯,untracked 零夾帶。
- Oracle:前端 48 檔/451 tests + type-check 0;後端 e2e 9 套件/296 tests(含 2 個新 R-04 契約案例)。
- 審查:iter-1 NEEDS_WORK(2 med + 3 low)→ 修復對 → iter-2 SHIP。
- 5 個需求 gate 全數 approve(R10);M2 milestone gate 待宣告。
- 遺留至後續:trash 面板懶載入(低)、i18n mock 對照表化 + key 正規化(低)、TOCTOU CAS(後端 follow-up)、R-02 對話框 focus trap(M4 R-14 處理)。
