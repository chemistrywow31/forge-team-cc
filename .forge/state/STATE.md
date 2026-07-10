# Forge State

**目前無進行中的 change。** 三案皆已 SHIPPED。

## ✅ SHIPPED: cddn-postship-review(2026-07-10)

- **任務**: agent team 覆審已 ship 的 cddn 優化,找沒修好的 + 新 bug 並修復
- **審查**: 4 平行 lens(R1 opus / R2·R3·R4 sonnet)→ 9 確認缺陷,RED→GREEN×4 批修復(`cde03b8..ae4e930`,10 commits)
- **頭號成果**: **中文搜尋回歸**(M3 的 $text 遷移讓繁中標題子字串搜尋失效,實測 PROVEN)——我特別下的假說 + mongodb-memory-server repro 抓出,單元測試全綠也漏;hybrid routing 修復 + CJK e2e 釘死
- **修復清單**: C1 CJK搜尋 · C2 config快取失效 · C5 DTO上限 · C3 aria-controls · C4 tablist標籤 · C6 ASR卸載 · L1 counter · L2 target-user cleanup · L3 redirect空白 · **D**(我 keep-mount 裁決失誤引入的 SharePanel eager-fetch,被 post-fix opus review 追子樹抓到 → lazy 修復)
- **Oracle**: 前端 503/505(唯二紅=owner WIP 未動)+ type-check 0 + build 0;後端 unit 37 + e2e 300 + type-check 0
- **過程教訓(worklog decisions D-PR7)**: 「無副作用」驗證必須遍歷 render 子樹,不能只查具名元件頂層——conductor 即席裁決的證據範圍要匹配結論範圍;external review-after-fix 是必要第二道網
- **Worklog**: `.worklog/202607/cddn-postship-review/phase-1-review/`(references + findings + decisions + 4-lens 原始報告)
- **未修(v2 觀察)**: R3-F2(use-chat listener,GC/style)· R4-F3(版本尾段紀錄,非資料遺失)· O-1(e2e 三套件並行 flaky,單跑 298/298)

## ✅ SHIPPED(前案)
- **cddn-ux-optimization**(56 commits,本次覆審對象):19/19 需求,四里程碑
- **litmus-impl-plan**:living spec `.forge/specs/litmus.md`

## 開放交接
- **U5**: owner WIP 測試 `use-target-user.test.ts`(唯二紅,斷言 pre-R-07 串行)—— owner 更新/刪除/授權三選一
- **v2 backlog**: R-16 Konva 鍵盤、T9 標註/術語、trash 懶載入、i18n mock 對照表、TOCTOU CAS、上述三個 v2 觀察項
- 下一任務:`/forge <task>` 開新案
