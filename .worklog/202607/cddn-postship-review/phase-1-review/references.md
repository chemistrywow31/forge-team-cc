# references — cddn-postship-review / phase-1-review

## 使用者指示
- R-U1 — Owner(2026-07-10):用 agent team 主持 code review、派工給合適的模型,確認這次優化有沒有沒修正好的部分或產生的新 bug,有的話修復。

## 審查對象
- R-C1 — cddn @ meet_ver_v2 HEAD cde03b8;全變更 diff 0eaad496..cde03b8(cddn-ux-optimization 的完整 56-commit 產出)
- R-C2 — 已歸檔規格:.forge/archive/cddn-ux-optimization/spec-delta.md(驗收基準)

## 審查產出(本 phase)
- R-F1 — notes-review-r1-r4.md(4 lens verbatim 報告)
- R-F2 — findings.md(conductor 彙整分級表 + 修復批次規劃)

## 基線 oracle(conductor 親跑)
- R-O1 — 前端 vitest 494/496(2 紅=owner WIP use-target-user.test.ts,pre-existing)
- R-O2 — 後端 jest unit 36/36;e2e 單獨跑 298/298 全綠;三套件(fe+be-unit+be-e2e)並行時偶現 1 flaky → 記為 O-1 觀察項
- R-O3 — R4 lens 的 CJK 假說以 mongodb-memory-server /tmp 腳本實測:$text「流年」0 命中、$regex「流年」1 命中、$text 全串 1 命中 → PROVEN

## Forge 章程
- R-P1 — forge-review SKILL.md(審查協議);R-P2 — dispatch-hygiene.md(findings 落檔);R-P3 — execution-contract.md(EC-3 oracle、anti-reward-hacking RED-first)
