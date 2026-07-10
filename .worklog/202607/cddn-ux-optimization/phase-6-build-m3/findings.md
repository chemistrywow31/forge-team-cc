# findings — cddn-ux-optimization / phase-6-build-m3

conductor 彙整;回溯 references.md R1–R12。

## BF3-1 七需求全數落地,含兩處審查追出的完成度缺口(R5, R8, R9)
R-05 text index + $text(ReDoS 面消除)· R-07 首載並行(race 以 requestSeq 守衛,審查裁定 sound)· R-08 FE 每 5 次 autosave 一次版本 commit + BE TTL cache(9 個失效點)+ snapshot-hint(雙端點 0 次 $lte)· R-10 ASR per-instance · R-11 錄音跨 tab 持續 + 行動存檔指示 · R-19 語義 token(badge+錯誤/成功文字)· R-20 登入導回(含反斜線防護)+ 旗標 tab disabled 態。iter-1 抓到 R-19 只做了 badge 沒做文字(RED 只釘 badge = 測試覆蓋缺口)與 R-20 反斜線向量,修復後 iter-2 SHIP。

## BF3-2 Forge 自身 infra 是本里程碑唯二 BLOCKED 來源(R6, R10)
兩次 BLOCKED 都不是 cddn 程式碼問題:path-policy glob 未涵蓋 cddn 後端測試命名(/test/ 單數、*-spec.ts 連字號)、post-edit hook 對 repo 外檔案跑錯 cwd 的 eslint 累積 122 strikes 後鎖死編輯。根修各一行(e6a8515、eb36a96),由 implementer 執行(conductor 無 hooks 寫權)。跨 repo 執行模式(Forge 在 A repo、目標在 B repo)是第一次實戰,兩個 hook 的單 repo 假設被實測暴露 → 移交 retro。

## BF3-3 特徵化測試的「過度釘死」教訓(R11;1facba2)
T04r 初版用順序佇列 mock 釘住了「查詢次序/次數」而非「輸出」,使計畫要求的 shared-snapshot 優化不可實作。改為 argument-keyed mock 後同樣的輸出斷言全數保持,優化得以落地並新增「至多 1 次 base fetch」RED。原則:特徵化釘輸出,不釘實作序——寫入後續 dispatch 條款。

## BF3-4 owner 未追蹤 WIP 測試與新 spec 衝突(R7, R12)
use-target-user.test.ts(session 開始前即存在的 27 個 untracked 檔之一)斷言「note 解析前不得 fetch self profile」——正是 R-07 依批准 spec 移除的串行行為。全套件 472/474,紅的只有這 2 案例;我們自己的 parallel-load 測試(已提交)覆蓋新契約。裁定:不碰 owner 的未提交工作(所有權邊界),呈 GATE M3 由 owner 裁決(更新/刪除/授權我們改)。

## BF3-5 效能 SLA 誠實狀態(R1, R3)
結構性驗收全數由單元/e2e oracle 證明;量化 SLA 維持 [oracle: UAT] 未造假:搜尋 <300ms(1000 筆)、Workbench 首互動 <3s、深版本重建 <500ms。registry 中對應 SKIP 列標「expires at UAT」→ GATE M3 的 UAT 項。

## BF3-6 最終狀態(R5, R7, R9)
- cddn meet_ver_v2:M3 共 22 commits(6259a32..7976285),全部任務可回溯;untracked 零夾帶(3 個 numerology WIP 測試維持 untracked)。
- forge-team-cc:2 個 infra commits(e6a8515、eb36a96)+ registry 更新序列。
- Oracle:前端 472/474(2 紅=範圍外 WIP)+ type-check 0;後端 unit 36 + e2e 298 + type-check 0。
- 審查:iter-1 NEEDS_WORK(3 JUDGMENT)→ 修復對(3022e13/7976285)→ iter-2 SHIP。
- 遺留:M4 剩 R-13/14/15(a11y);v2 清單不變;owner WIP 測試決策待 gate。
