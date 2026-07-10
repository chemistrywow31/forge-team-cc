# findings — cddn-postship-review / phase-1-review

> conductor 彙整 4 個平行審查 lens 的發現(post-ship,cddn @ cde03b8 meet_ver_v2)。
> 各 lens 原始報告以 attribution 附於 notes-review-r{1,2,3,4}.md。基線 oracle:前端 494/496
> (2 紅=owner WIP),後端 unit 36 + e2e 298(單獨跑全綠;三套件並行時偶現 1 flaky,見 O-1)。

## 分級彙整(去重後)

### 立即修(真回歸 / 明確缺陷)

| # | 來源 | 嚴重度 | 檔案 | 問題 | 類別 |
|---|------|--------|------|------|------|
| C1 | R4-F1 | **CRITICAL**(zh-Hant 產品) | notes.service.ts:68 + note.schema.ts:78 | **$text 預設 english analyzer 對無空白 CJK 標題整串當一個 token → 中文子字串搜尋回 0 結果(實測 PROVEN);舊 $regex 原本可以** | M3-T01 引入的新回歸 |
| C2 | R4-F2 | HIGH | config-items.service.ts:245/253/266 | 三個 reorder 方法未 bustTreeCache → 管理端重排序後 workbench 供 60s stale 樹 | M3-T04 引入的新回歸 |
| C3 | R1-F1 | MEDIUM | side-panel.tsx:351 | 4/5 tab 的 aria-controls 指向未渲染的 panel(dangling IDREF)→ 讀屏 tab→panel 導覽斷裂 | M4-T03 引入的新回歸 |
| C4 | R1-F2 | MEDIUM | side-panel.tsx:343 | tablist aria-label 誤用 ASR tab 的 key → 整個 tab group 被讀成「語音辨識」 | M4 copy bug |
| C5 | R2-F1 | MEDIUM | list-notes-query.dto.ts:8 | search 欄位無 @MaxLength → 超長字串灌入 $text 的 DoS 面(注入已排除) | M3-T01 遺漏的邊界 |
| C6 | R3-F3 | MEDIUM | use-transcription.ts:128-132 | 卸載只 close() 未 null onclose/onmessage/onerror → 死元件上 setState(React18 no-op 但不潔) | M3-T07 引入 |

### 順手修(低優先但明確、cheap、防禦性)

| # | 來源 | 嚴重度 | 檔案 | 問題 |
|---|------|--------|------|------|
| L1 | R3-F4 | LOW | use-workbench.ts:51/93 | autoSaveCountRef 未在 noteId change 時 reset → 跨筆記版本節奏錯亂(server 409 兜底,非資料遺失) |
| L2 | R3-F5 | LOW | use-target-user.ts:89 | 投機 /users/me fetch 無 cleanup → 卸載時 setState-after-unmount + 未取消請求 |
| L3 | R2-F2 | LOW | login-form.tsx:22 | isSafeInternalPath 未擋前導空白/控制字元(目前僅走 router.replace 無實際 exploit;防禦縱深) |

### 記錄不修(非 bug / 越 scope)

- R3-F2(use-chat abort listener 未顯式移除:GC 以 controller 為單位回收,純 style)
- R4-F3(version-decouple 尾段可能缺版本紀錄:非資料遺失,手動儲存有恢復路徑;屬 data-history 完整性,列 v2)
- O-1(後端 e2e 三套件並行時偶現 1 flaky,單獨跑 298/298 綠:測試隔離/資源競爭,列 v2 觀察項——非產品 bug)

## 已驗證無虞(reviewer 實測 CLEAN,優化未破壞)

decouple↔conflict 交互(CONFLICT 的 autosave 不推進版本節奏也不發 version POST,patchCalls=5/versionPosts=0)· noteUpdatedAtRef 僅經 save-ack 前移、retry 重送同 stale token(正確樂觀鎖無 livelock)· keep-mount ASR 用 display:none 移出 tab order+AT tree(無 focus-in-aria-hidden 陷阱)· default tab 永遠落在 enabled· mobile save-status 五態齊含 conflict 色· $text 運算子注入(排除)· config cache 跨用戶洩漏(排除,全域 admin 參考資料)· modal focus trap 對稱增減 listener + document.contains 還焦守衛· snapshot-hint 邊界(hint.version<=target 恆真,fallback 正確)· api-stream reader releaseLock(abort 時 finally 釋放)

## 修復批次規劃(medium lane,wave=1,每批 RED→GREEN)

- **Batch A 後端**(C1 + C2 + C5):notes 搜尋 hybrid routing + config reorder bust + DTO 上限。三檔獨立,一次 RED 一次 GREEN。
- **Batch B 前端 a11y**(C3 + C4):side-panel aria-controls + tablist label。同檔。
- **Batch C 前端 runtime**(C6 + L1 + L2 + L3):use-transcription/use-workbench/use-target-user/login-form。四檔各自小修。

C1 是本次審查的頭號成果:一個對繁中產品致命、但單元測試全綠、UAT 也難立即察覺的靜默搜尋回歸,由「特別下的假說 + 實測 repro」抓出。
