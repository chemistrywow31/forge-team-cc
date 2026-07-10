# references — cddn-ux-optimization / phase-6-build-m3

## 上游依據
- R1 — `.forge/changes/cddn-ux-optimization/plan/m3-perf.md`(16 任務定義,binding)
- R2 — `.forge/changes/cddn-ux-optimization/spec-delta.md`(R-05/07/08/10/11/19/20)
- R3 — `.forge/changes/cddn-ux-optimization/test-cases.md`
- R4 — `.forge/state/HANDOFF.json`(任務記錄、escalations)

## 目標 repo 證據(cddn @ meet_ver_v2)
- R5 — M3 commit 序列(6259a32..7976285,22 commits):ac9903f/e636f91/c202406(R-05)· b512ba6/d66a901(R-07)· db679f1/c83e3b8(R-08 FE)· 7969842/672a447/1facba2/cc8d674(R-08 BE)· 86314fd/e39b589(R-19)· f8e8ad2/09b743f/abc25f6(R-20)· b70933f/39a125f(R-10)· 6d5c806/4f01ed4(R-11)· 3022e13/7976285(review-fix M3-T09r/T09)
- R6 — forge-team-cc infra commits:e6a8515(M3-T00 path-policy glob 補洞)· eb36a96(M3-T00b post-edit hook 跨 repo 放行)
- R7 — 累積 oracle(conductor 親跑):前端 55 檔中 54 過/472 tests 過(2 fail = owner 未追蹤 WIP,見 findings)· fe/be type-check 0 · be unit 36 · be e2e 9 套件/298

## 審查
- R8 — `notes-code-review-m3-iter1.md`(NEEDS_WORK:R-19 半完成、R-20 反斜線、R-11 flag 範圍)
- R9 — `notes-code-review-m3-iter2.md`(SHIP:三項 resolved)

## 過程事件
- R10 — BLOCKED ×2 均為 forge 自身 infra:path-policy glob 缺口(→e6a8515)、post-edit hook 跨 repo eslint 誤報累積 122 strikes(→eb36a96 + conductor 清除);詳 HANDOFF resolved_escalations
- R11 — 測試基建缺陷 ×2(T04r 順序佇列 mock 過度釘死、T06r useSearchParams 靜態 mock)→ 原作者續跑修復
- R12 — owner 未追蹤 WIP 測試 use-target-user.test.ts 斷言 pre-R-07 串行行為 → 與已批准 spec 相反,conductor 裁定不碰 owner WIP,呈 GATE M3 決策項
