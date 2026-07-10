# decisions — cddn-postship-review / phase-1-review

## D-PR1 Lane = medium(不是 micro,也不是 large)
- **決策**:post-ship 修復走 medium — RED→GREEN 修復迴圈 + 修復後 code-review + 單一 ship gate。
- **理由**:9 個發現跨前後端多檔、含 1 個 CRITICAL 回歸,不是 micro;但範圍界定明確(修已知清單,不新增功能),不需 large 的里程碑結構。
- **替代(否決)**:micro(9 修跨 6+ 檔,超 micro 界);large(無新需求探索,里程碑是過度結構)。

## D-PR2 四維平行審查,模型依判斷密度路由(R-U1)
- **決策**:R1 跨里程碑回歸=opus(四波疊編輯的交互最需判斷)、R2 安全 / R3 前端執行期 / R4 後端=sonnet;皆 code-reviewer(唯讀,可跑 Bash 實測)。
- **理由**:owner 指示依複雜度分派;跨里程碑交互推理是最高判斷密度 → opus;其餘為聚焦清單掃描 → sonnet 足夠且可平行。
- **替代(否決)**:全 opus(成本×4 無對應增益);單一 reviewer 全掃(context 爆 + 無視角去相關)。

## D-PR3 R4 下「中文 $text 斷詞」的具體假說,要求實測而非臆測
- **決策**:R4 dispatch 明列「MongoDB 預設 english analyzer 對無空白 CJK 整串當一 token → 子字串搜尋失效」假說,並要求以 mongodb-memory-server 寫 /tmp repro 證明或反證。
- **理由**:這是「單元測試全綠、UAT 也難即時察覺」的靜默回歸——M3-T01r 的 TC-R05-02 用英文詞驗 $text 語義,恰好繞過了 CJK 破綻;唯有針對性假說 + 實測能揭露。結果 PROVEN。
- **替代(否決)**:讓 reviewer 自由發揮(可能漏掉;$text 遷移表面「有測試、綠燈」極具迷惑性);信任既有測試(TC-R05 正是盲點所在)。
- **教訓**:遷移類優化(換底層機制)的測試必須涵蓋產品的真實資料形態(此處=無空白中文),而非只用通用範例。→ retro 晉升候選。

## D-PR4 分三批修,批內同檔序列、批間 wave=1
- **決策**:Batch A 後端(C1+C2+C5)、B 前端 a11y(C3+C4 同 side-panel)、C 前端 runtime(C6+L1+L2+L3);每批 test-engineer RED → implementer GREEN。
- **理由**:同檔案編輯不並行(side-panel 的 C3+C4 必須同一 GREEN);後端與前端獨立但 wave=1 保持審計簡單;RED-first 對 bug 修復是 anti-reward-hacking 的證據(先證 bug 存在,修後證消失)。
- **替代(否決)**:一次全修(diff 太大、review 難聚焦、revert 粒度差);逐發現一 commit(同檔多次觸碰破壞原子性)。

## D-PR5 C1 修法 = hybrid routing,不引入新基建
- **決策**:採 reviewer 的務實方案——查詢含 CJH 碼點走 $regex(子字串、CJK-safe),純 ASCII/Latin 走 $text(保留 index、快);text index 留著。
- **理由**:單 VM Docker 部署,Atlas Search 的 CJK analyzer 不可用;hybrid 一次修復回歸且不退回「全 $regex」丟失 Latin 的 index 效能。R-04/樂觀鎖與其他 filter 不受影響。
- **替代(否決)**:全退 $regex(丟 M3-T01 的 Latin index 效益);等 Atlas Search(部署不支援);tokenized keywords 欄位(需 migration + 寫入改動,超修復 scope)。

## D-PR6 三個 LOW 一併修,兩項純 style/非 bug 記錄不修
- **決策**:L1/L2/L3(counter reset、target-user cleanup、redirect 空白字元)隨 Batch C 修(cheap、明確、防禦性);R3-F2(GC style)、R4-F3(非資料遺失)、O-1(flaky)記入 v2/觀察,不修。
- **理由**:LOW 但確定性的正確性/防禦修復順手做完;純風格與非 bug 項不修以免 scope 膨脹,誠實記錄去向。

## D-PR7 C3 修法裁決:keep-mount vs aria-controls-on-active,以及我的裁決失誤(誠實記錄)
- **事件**:C3 有兩解——(a) 只在 active tab 出 aria-controls、只渲染 active panel(最小);(b) 全 panel keep-mount(inactive hidden)。implementer 交 (b);我一度指示改回 (a),但 (a) 與 M4 的 TAB-04(每個 tab 必須有 aria-controls)互斥——implementer 正確拒改測試、回報 NEEDS_CONTEXT。
- **裁決 v1(錯)**:我驗證「SharePanel 頂層無 fetch(只 useTranslations/useAuth)」後,裁定 (b) keep-mount 無 fetch 副作用、保留之。**這個裁決有缺陷**:我只查了 SharePanel 頂層,沒往下追它渲染的子元件(StudentShareList/ShareLinkList),而 fetch 正藏在那兩個孫元件的 hook(useNoteSharing/useShareLinks)。
- **攔截**:post-fix opus review(finding-1)追到子樹,證明 keep-mount 讓 2 個 sharing GET 在每次開 workbench 時發(即使不開 sharing tab)——正是「修 a11y 引入效能回歸」,我原本擔心卻放行的那類。
- **裁決 v2(對)**:Batch D——保留 keep-mount 容器(TAB-04+C3 相容),但 SharePanel 收 `active` prop,未 active 時不掛載 fetch 子樹(lazy);切回時 refetch = pre-C3 原行為。RED(f7cbdb3)→ GREEN(ae4e930)→ re-review SHIP。
- **教訓(retro 候選)**:「無 fetch/無副作用」的驗證必須遍歷 render 子樹,不能只查具名元件頂層;證據涵蓋範圍要匹配結論範圍。conductor 的即席裁決若基於不完整證據,external review(尤其 opus 追子樹)是必要的第二道網——此例證明 review-after-fix 不是形式。

## D-PR8 全程 RED-first,四批修復皆 test-first(anti-reward-hacking)
- **決策**:9 缺陷 + 1 迴歸修復全部 test-engineer RED(證 bug 存在)→ implementer GREEN(證 bug 消失);頭號 C1 中文搜尋以 e2e 實測釘死。
- **理由**:bug-fix 最易「宣稱修好」而無證;RED-first 讓每個修復都有「修前紅、修後綠」的外部 oracle 證據鏈。C1 尤其——沒有 CJK e2e,誰都無法確信中文搜尋真的回來了。
- **替代(否決)**:直接改 code 跑既有測試(既有測試正是盲點,TC-R05 用英文詞恰好繞過 CJK 破綻)。
