# references — cddn-ux-optimization / phase-5-build-m2

## 上游依據
- R1 — `.forge/changes/cddn-ux-optimization/plan/m2-data-safety-core-ux.md`(任務定義,binding;逐需求 gate 節奏)
- R2 — `.forge/changes/cddn-ux-optimization/spec-delta.md`(R-01/R-02/R-03/R-04)
- R3 — `.forge/changes/cddn-ux-optimization/test-cases.md`(TC-R01-*/R02-*/R03-*/R04-*;M2 GAPS 清空)
- R4 — `.forge/state/HANDOFF.json`(completed_tasks_m2* 記錄與 concerns)

## 目標 repo 證據(cddn @ meet_ver_v2)
- R5 — M2 commit 序列(f70eb3c..6259a32,14 commits):642d88e/9dd129b(R-04 BE)· 385267b/0d01197/2084346(R-04 FE)· 0fa7119/d315dbe(R-01)· 9be84f7/c5a8bd8/5a52159(R-02)· be0673c/5dcdc71(R-03)· de5362e/6259a32(R-03 修復對)
- R6 — 關鍵實作點:notes.service.ts:172-193(409 契約)· use-workbench.ts:56-58,93,137(noteUpdatedAtRef 生命週期 + conflict 保留)· side-panel.tsx:305(versions tab)· version-timeline.tsx:95-109(danger confirm)· dashboard-view.tsx:90,114,170-172(誠實 toast + refetchTrash)
- R7 — 累積 oracle(conductor 親跑 2026-07-10):前端 48 檔/451 tests PASS + type-check 0;後端 e2e 9 套件/296 tests PASS

## 審查
- R8 — `notes-code-review-m2-iter1.md`(NEEDS_WORK:誠實測試 F1 + undo 可達性 F2 + 3 low)
- R9 — `notes-code-review-m2-iter2.md`(SHIP:F1/F2/F3/F5 resolved,F4 跳過論證成立)

## Gate 軌跡(本 phase 內)
- R10 — R-04 BE gate approve(07-10)· R-04 FE gate approve · R-01 gate approve · R-02 gate approve · R-03 gate approve(HANDOFF gate_log)

## 過程事件
- R11 — subagent 中途斷線 ×1(M2-T05)→ SendMessage 續跑一次恢復(M1 D-B6 程序沿用)
- R12 — 測試檔型別/import 缺陷 ×2(T02r afterEach 未用、T04r fixture 型別)→ 各由原作者續跑修復;T05r 起 dispatch 加入型別紀律條款後歸零
- R13 — M2-F2 commit 標為 M2-T06(commit-msg hook 格式),對映記錄於 HANDOFF
