# references — cddn-ux-optimization / phase-7-build-m4

## 上游依據
- R1 — `.forge/changes/cddn-ux-optimization/plan/m4-a11y.md`(6 任務,binding;OQ-1 = WCAG 2.2 AA 非畫布)
- R2 — `.forge/changes/cddn-ux-optimization/spec-delta.md`(R-13/R-14/R-15;R-16 → v2)
- R3 — `.forge/changes/cddn-ux-optimization/test-cases.md`
- R4 — `.forge/state/HANDOFF.json`

## 目標 repo 證據(cddn @ meet_ver_v2)
- R5 — M4 commit 序列(7976285..cde03b8,8 commits):98e0359/2688beb(R-13)· 7aadcfa/a7909f0(R-14)· 5a3a518/99a74b2(R-15)· f236ec4/cde03b8(review-fix M4-T04r/T04:tab 攤平)
- R6 — 關鍵實作點:input.tsx useId+describedby/invalid · modal.tsx focus trap(keydown 重算)+restore(document.contains 防護)· side-panel.tsx 單一 button[role=tab] APG(roving tabindex、arrow 跳過 disabled)· transcript-display role=log/polite · chat-panel role=status
- R7 — 累積 oracle(conductor 親跑):前端 494/496(2 紅=owner WIP,範圍外)+ type-check 0 + production build 0

## 審查
- R8 — `notes-code-review-m4-iter1.md`(SHIP w/ FINDING-2 med:巢狀 tab 反模式;conductor 裁定即修不等 UAT)
- R9 — `notes-code-review-m4-iter2.md`(SHIP:攤平完成、guard 遷移 token-only、行為不變)

## 過程事件
- R10 — M4-T02 的 modal 還焦 body-fallback 啟發式:審查裁定 KEEP(document.contains 防護、常見情境更優)
- R11 — 9 個舊 tab guard 查詢 button→tab 遷移(f236ec4,accessible name 不變)——語義收緊,依 D-M2-1 先例授權
