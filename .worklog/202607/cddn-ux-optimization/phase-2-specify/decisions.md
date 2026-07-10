# decisions — cddn-ux-optimization / phase-2-specify

每項決策附理由、被否決替代方案、findings(SY-*)/references(R*)回溯。findings.md 內容因 harness 阻擋 report-shaped 檔名,由 conductor 從 spec-analyst 返回文字落檔;本檔的 SY-* 指標對應該內容。

## D-9 需求以主題群為單位,一主題可拆多需求(非嚴格一對一)
- **決策**:遵 D-8 以 14 主題為組織骨幹,但當一主題含多個可獨立驗收/獨立失敗的行為時拆為多需求(如 T1→恢復 tab / 還原確認 / 時間軸 i18n);同根因跨主題的碎片彙整為單一需求(i18n 碎片 T1+T7+T12→一個 R-12)。
- **理由**:每個 MUST 需可獨立測(forge-write-spec);獨立失敗的行為分開才能各自 Given/When/Then。同根因彙整避免重複計數(R1 §1 去重註記已示範同根因多 lens 重複)。
- **替代(否決)**:(a) 嚴格一主題一需求——版本歷史三缺口塞進一個需求則無法分別驗收;(b) 逐 lens 發現一需求——D-8 已否決(plan 膨脹)。
- **回溯**:SY-1、R1 §1、R10 D-8、R11。

## D-10 五個 PO 問題保留為 OPEN QUESTIONS + 建議預設,依賴需求標 conditional
- **決策**:findings §5 五問於 spec-delta 開 OPEN QUESTIONS 段,各附「建議預設 + 理由」;受其 gate 的需求標 `[conditional: OQ-n]`,gate 前不定案該需求是否納入本輪。
- **理由**:forge-discover 禁 silently resolve;但 anti-sycophancy 要求給立場——故「給建議預設」而非「留空待答」。conditional marker 讓 PO 一個裁決即決定一組需求去留,gate 決策成本低。
- **替代(否決)**:(a) 代 PO 拍板——違反 discover 紀律且五問皆牽動 scope/工作量;(b) 只列問題不給建議——違反 Rule 8,PO 缺決策依據。
- **回溯**:SY-2、R1 §5、R11 forge-discover、CLAUDE.md Rule 8。

## D-11 T2 回收站定位為「規格落差補齊」列 P1,非新功能
- **決策**:T2 回收站 UI 列 P1 高優先,理由是補齊 CDDN-SPEC §2.1 已承諾但前端缺席的能力,非新增功能。
- **理由**:§2.1 明文回收站機制;後端 API 齊備;誤刪不可自助復原=資料損失風險(R3 F2/R5 F-3/R6 F-9 三 lens 收斂);純既有 API 接線,effort M。「補已承諾規格」的正當性高於「新功能」。
- **替代(否決)**:列 P2——低估資料損失風險;三 lens 收斂 severity 為 CRITICAL→HIGH,不宜降。
- **回溯**:SY-3、R9 §2.1、R3 F2、R5 F-3、R6 F-9、R8。

## D-12 優先矩陣以「lens severity 共識 × effort 推估」定位,收斂度加權
- **決策**:assessment.md 優先矩陣兩軸=user-impact(lens severity 共識,≥2 lens 收斂加權)× implementation-effort(從 lens 建議行推估 S/M/L)。每 T1–T14 落一格。
- **理由**:severity 已由 5 lens 獨立校準(其中 T1/T2/T9 多 lens 收斂→可信度最高);effort 從各 lens 一行建議可穩定推估(單行/接線/新建三檔)。避免 reviewer 個人偏好排序(u-team synthesis skill 品質檢查點:優先序反映使用者衝擊與相依,非審查者偏好)。
- **替代(否決)**:(a) 純 severity 排序無 effort 軸——無法辨識「速贏」(高衝擊低成本)應先做;(b) 工作量估細到工時——specify 階段過早,交 task-planner。
- **回溯**:SY-4、R1 §1、R11 u-team synthesis、各 lens 建議行。

## D-13 里程碑分組:M1 速贏 → M2 資料安全+核心 UX → M3 效能 → M4 a11y
- **決策**:design.md 提議四里程碑。排序原則:資料安全(不可逆)先於效能(可漸進);速贏(高回報低風險)先行;a11y 依 OQ-1 條件展開置末。
- **理由**:T3 autosave 互蓋是唯一 CRITICAL 資料損失(R6 F-1),須最早;M1 全為外部-oracle 密集的低風險改動,適合 overnight 建立動能(CLAUDE.md:overnight 僅限 build/verify);M4 需 OQ-1 裁決,置末使其 gate 不阻塞前三里程碑。
- **替代(否決)**:(a) 純照 severity 混排——資料安全與效能交錯,人 gate 節奏亂;(b) 效能先於資料安全——搜尋慢可忍,靜默資料互蓋不可忍,順序錯。
- **回溯**:SY-7、R7 NEXT、R6 F-1、R1 severity。

## D-14 每需求帶 complexity {S|M|L} + suggested-model {haiku|sonnet|opus} 標籤
- **決策**:spec-delta 每需求標複雜度與建議模型,供 task-planner 路由。映射:S/純機械改動→haiku;M/一般實作→sonnet;L/跨層契約或判斷密集→opus(至少該任務的 RED 或 review 面)。
- **理由**:owner 明令依複雜度分派模型(dispatch 指示 + R10 D-5 已於 phase-1 建立同原則:盤點型 sonnet、判斷型 opus)。在需求層預標,task-planner 不需重判。
- **替代(否決)**:不標,全交 task-planner——重複判斷且失去 spec-analyst 對複雜度的第一手判斷;全 opus——成本×N 無對應品質增益(R10 D-5 已否決同理由)。
- **回溯**:SY-4、dispatch 指示、R10 D-5。註:標籤為建議,task-planner 保留最終路由權(執行者 sonnet 是 constitution 預設,haiku/opus 為該任務特性的偏移)。

## D-15 CDDN-SPEC 落差記為 design.md 建議,本輪不改寫 cddn living spec
- **決策**:發現的 CDDN-SPEC 過時處(§2.6 分享實為完整、§2.2 標註未實作、§9.4 術語未接線)記入 design.md「建議 cddn 團隊 spec 更新」段;本輪 spec-delta 僅描述對現有實作的優化,不動 CDDN-SPEC.md。
- **理由**:dispatch scope-guard 明列 CDDN-SPEC 改寫 out of scope;cddn living spec 非本 Forge change 所有。落差有記錄(可回溯)但不逾權改寫他隊 spec。
- **替代(否決)**:直接改 CDDN-SPEC 對齊現況——越權且違 scope-guard;完全不記落差——喪失對 cddn 團隊有價值的回饋。
- **回溯**:SY-6、dispatch scope-guard、R9。

## D-16 verify-oracle:效能量化目標標 UAT/manual,不假裝單元 test 涵蓋
- **決策**:效能量化驗收(搜尋<300ms、重建<500ms、載入<2s、canvas 60FPS)標為 UAT/manual measure;僅結構性改動(index 存在、409 契約、AbortController 存在、aria 屬性存在)由 Vitest/Jest oracle 涵蓋。
- **理由**:EC-3 不宣稱未跑的 oracle;靜態改動的單元 test 只能證「機制到位」不能證「達標延遲」;量化 SLA 需實測環境(1000 筆資料、build 產物)。誠實標註驗證方式優於虛報覆蓋。
- **替代(否決)**:把量化目標寫成單元 test 斷言——mongo-memory-server 的延遲不代表生產;會產生綠燈假象。
- **回溯**:SY-8、R8、EC-3(execution-contract)。
