# references — cddn-ux-optimization / phase-4-build-m1

## 上游依據
- R1 — `.forge/changes/cddn-ux-optimization/plan/m1-quick-wins.md`(任務定義,binding)
- R2 — `.forge/changes/cddn-ux-optimization/plan/roadmap.md`(模型路由、gate 節奏)
- R3 — `.forge/changes/cddn-ux-optimization/spec-delta.md`(R-06/R-09/R-12/R-17/R-18/R-21)
- R4 — `.forge/changes/cddn-ux-optimization/test-cases.md`(TC 登記,test-engineer 維護)
- R5 — `.forge/state/HANDOFF.json`(任務完成記錄,含 concerns)

## 目標 repo 證據(cddn @ meet_ver_v2)
- R6 — M1 commit 序列(git log 0eaad496..f70eb3c,12 commits):9507e96 / 556bb43 / 145572c / 4dea906 / 5a4ba16 / 97adfd3 / a729ec2 / 87d1940 / 2d0f7cb / ed55ed6 / ab3f864 / f70eb3c
- R7 — `packages/frontend/src/components/ui/search-bar.tsx:9,17,37`(既有 debounceMs=300 — T04 noop 依據)
- R8 — `packages/frontend/src/components/layout/app-shell.tsx:169,210-217`(既有 minRole gate — T06 noop 依據)
- R9 — 累積 oracle:vitest 全套件 44 檔/438 tests PASS(conductor 於 2026-07-10 實跑;T03 後 429、F1 後 438)

## 審查
- R10 — `notes-code-review-m1-iter1.md`(NEEDS_WORK,F1-F4)
- R11 — `notes-code-review-m1-iter2.md`(SHIP,F1/F2/F3 resolved)

## 過程事件
- R12 — subagent 中途斷線 ×2(M1-T03 initial、M1-T05 initial)→ SendMessage 續跑恢復(dispatch-hygiene 窄例外)
- R13 — commit-msg hook 強制 M#-T## 格式 → 修復任務 M1-F1r/F1 在 commit 上標為 M1-T08r/T08(對映記錄於 HANDOFF)
