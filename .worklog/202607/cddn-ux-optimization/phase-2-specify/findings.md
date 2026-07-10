# findings — cddn-ux-optimization / phase-2-specify

> Attribution: authored by spec-analyst (subagent, model opus, agentId ab8aee0425e56046a),
> dispatched by conductor 2026-07-09, change cddn-ux-optimization phase-2-specify.
> Harness blocks subagent writes of findings-named files; returned as text and persisted
> verbatim by conductor per dispatch-hygiene.md Findings Persistence Procedure.

綜合分析:把 phase-1 的 14 收斂主題轉為需求前的判斷。每項回溯 references.md(R1–R11)。

## SY-1 主題→需求映射不是一對一(來源 R1 §1, R10 D-8)
14 主題並非各對一個需求。分析後的映射:
- T1(版本歷史被隱藏+半成品)拆為三個可測需求:恢復 tab 入口、還原前確認框、時間軸 i18n——因三者可獨立驗收且獨立失敗(R3 F1/F8, R4 F-01/F-02/F-04, R5 F-10)。
- T3(autosave 互蓋)是唯一 CRITICAL 資料安全項,單一需求但跨前後端(R6 F-1)。
- T12(i18n 碎片)與 T1 的時間軸 i18n、T7 的 ASR state i18n 重疊——彙整為「使用者可見英文碎片全面 i18n 化」一個需求,避免同根因重複計(R4 F-01/F-07/F-13, R5 F-8)。
- T10(部署速贏)三子項(gzip/字體 preload/docker limits)彙整為一需求群但 gzip 單列(單行、影響最大,R7 HIGH-1)。
結論:得 ~21 個需求(R-01..R-21),涵蓋全部 14 主題,無主題遺漏(見 SY-9)。

## SY-2 五個 PO 問題是硬相依,不可代 PO 決定(來源 R1 §5, R11 forge-discover)
forge-discover 明令「idea 不健全直說並給替代;不 silently resolve open question」。五問各自 gate 一組需求:
- Q1 WCAG 2.2 AA 目標?→ gate T6 全部嚴重度與工作量。建議預設:非畫布互動採 AA(表單/tab/modal/live-region 可低成本達標),Konva 畫布鍵盤替代降級 v2 known-gap。理由:表單/modal/tab 修復 S/M 級且惠及所有鍵盤使用者;Konva 鍵盤放置獨立大工程,綁進本輪拖垮里程碑。
- Q2 行動為正式支援目標?→ gate T7 mobile 子項。建議預設:桌面為主、行動可用但非一等。理由:R6 裁決 responsive 完整(WW-1);核心工作流在桌面三欄;行動列不回歸即可。
- Q3 版本 tab 註解=未完成隱藏 or 暫停?本輪恢復?→ gate T1 全部。建議預設:本輪恢復。理由:後端 API+VersionTimeline 皆就緒,缺口僅 tab 註解+i18n+確認框;S-4 是 P2 主任務;註解字串 "hidden for now — re-enable when ready" 佐證就緒即開。
- Q4 numerology 定位?→ gate 單一低優先需求(R3 F9)。建議預設:維持 master-only,修正導航一致性,不擴功能。理由:無 CDDN-SPEC 對應章節(KU-6 未解),定位模糊時最小改動=消矛盾。
- Q5 自由標註(§2.2)+DivinationTerm 納入本輪 or v2?→ gate T9。建議預設:標 v2,本輪不補繪製 UI。理由:兩者皆「資料層完整、UI 零入口」死功能;補完 L 級新建,屬新功能建設非修復已審計摩擦,越 scope-guard。
每個 gate 需求標 conditional marker。

## SY-3 T2(回收站)是規格落差,非新功能(來源 R9 §2.1, R3 F2, R5 F-3, R6 F-9)
CDDN-SPEC §2.1 明文「軟刪除…提供回收站機制,避免意外刪除卜卦紀錄」。後端 GET /notes/trash + POST /:id/restore 已實作(R8)。前端零入口。故 T2 不是加新功能,是補齊規格已承諾但前端缺席的能力——優先序應高(P1),誤刪不可自助復原是資料損失風險,且完全在既有 API 上接線,工作量 M。

## SY-4 優先矩陣座標:user-impact × implementation-effort(來源 R1 severity 共識 + 各 lens 建議行)
以兩軸定位每主題:user-impact 取 lens severity 共識並以「多 lens 收斂」加權;effort 從各 lens 建議行推估(單行 config/nginx=S;既有 API 接線 or 元件級=M;新建互動/跨層契約=L)。落點:
- 速贏(高衝擊×S):T10 gzip、T1 時間軸 i18n、T4 前端 debounce、T7 base64 btoa 一行、T11 SSE AbortController。
- 核心投資(高衝擊×M):T2 回收站、T1 tab 恢復+確認框、T3 autosave 樂觀鎖(跨層)、T4 text index、T5 載入瀑布、T8 token 化。
- 穩定性(中高×M):T14 autosave/version 解耦、T5 configTree 快取、T13 登入回目標 URL+tab disabled 態。
- a11y(條件性,S~L):T6 表單/modal/tab/live-region(S~M 惠及全體)vs Konva 鍵盤(L,v2)。
- park(低或越 scope):T9 標註+術語(v2)、numerology 僅修導航、F-14 空白態插畫(純美化)。

## SY-5 保留清單是硬約束(來源 R1 §4)
17 項 WORKS-WELL 資產優化時不可回歸。關鍵交集:token 系統(WW-1)——T8 必須新增語義 token 而非改主幹;SaveStatus 四態(WW-3)——T3 只擴充 conflict 態;ConfirmDialog(WW-2)——T1 重用;KeyboardSensor(WW-10)——T6 tab a11y 不破壞既有 dnd 桌面鍵盤;Konva dynamic import+memo+精確 selector(WW-4)——T5 不退回既有正確模式。每相關需求帶「保留:{asset}」註記。

## SY-6 CDDN-SPEC 本身不改寫,落差記為建議(來源 dispatch scope-guard, R9)
本輪優化既有產品;CDDN-SPEC.md 是 cddn 的 living spec,非本 Forge change 所有。規格落差(§2.6 分享實為完整、§2.2 標註未實作、§9.4 術語未接線)記為 design.md 建議,不動 CDDN-SPEC。spec-delta 描述對現有實作的優化,驗收對照現況+憲章判準。

## SY-7 里程碑結構推導(來源 R7 NEXT 優先序 + R1 severity + SY-4 矩陣)
- M1 速贏批:純低風險高回報(gzip、i18n 碎片、debounce、btoa、SSE abort、字體 preload)——外部 oracle 密集、可 overnight。
- M2 資料安全+核心 UX:T3 autosave 樂觀鎖(最高資料風險先做)、T2 回收站、T1 版本歷史恢復——每項人 gate。
- M3 效能工程:T4 text index、T5 載入瀑布+configTree、T14 版本解耦、T7 store per-instance。
- M4 a11y 契約:T6 表單/modal/tab/live-region(依 Q1)。
排序理由:資料安全(不可逆)先於效能(可漸進);速贏先行建立動能且風險最低;M4 依 Q1 條件展開。

## SY-8 verify-oracle 策略(來源 R8 commands)
- 前端行為/i18n/token:npm run test -w packages/frontend(Vitest)+ type-check -w packages/frontend。
- 後端契約(text index、樂觀鎖 409、版本解耦):npm run test -w packages/backend(Jest)+ test:e2e -w packages/backend。
- 全域:npm run lint、npm run build。
- 效能量化目標(搜尋<300ms、重建<500ms、載入<2s):靜態改動無法由單元 oracle 證明→標 UAT/manual,不假裝單元 test 涵蓋(EC-3)。
- a11y:Vitest+testing-library 可測 role/aria 屬性存在;實際讀屏/axe 屬 UAT。

## SY-9 completeness 核對(每主題→需求)
T1→R-01/R-02/R-12;T2→R-03;T3→R-04;T4→R-05/R-06;T5→R-07/R-08;T6→R-13/R-14/R-15(+v2 R-16);T7→R-10/R-11/R-12;T8→R-19;T9→v2(OQ-5);T10→R-17/R-18;T11→R-09;T12→R-12;T13→R-20;T14→R-08。全 14 主題有落點,無遺漏。

## SY-10 anti-sycophancy 立場(來源 R11, CLAUDE.md Rule 8)
明確 park 並給理由:F-14 空白態插畫(純美化非摩擦,park);numerology 功能擴大(定位未確認前不投資,僅修導航);T9 標註+術語(L 級新建越 scope-guard,v2);Konva 鍵盤替代(L 級綁進本輪拖垮里程碑,v2 known-gap)。不 park 的高風險項一律入 M2 且逐個人 gate。
