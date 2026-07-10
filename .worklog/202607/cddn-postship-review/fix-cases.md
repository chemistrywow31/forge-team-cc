# Fix Cases — cddn postship-A/B

## GAPS
(none — all five defects covered across Batch A and Batch B)

## Registry

| TC-id | Defect | Scenario (G/W/T) | Test file::name | Status |
|-------|--------|-------------------|-----------------|--------|
| TC-C1-01 | C1 CJK $text regression | Given note title "王小明流年運勢", when searching "流年", then results contain the note | test/notes.e2e-spec.ts :: TC-C1-01: searching CJK substring "流年" returns the note whose title contains it | RED — `expect(ids).toContain(cjkNoteId)` fails; ids=[] (empty — $text english analyser treats entire CJK title as one token) |
| TC-C2-01 | C2 reorder stale cache | Given tree cached (cat-A first), when reorderCategories puts cat-B first, then next findAllCategoriesTree within TTL returns cat-B first | src/config-items/config-items.service.spec.ts :: TC-C2-01: tree returned after reorderCategories reflects the new order | RED — `expect(after[0].title).toBe('Cat B')` fails; received "Cat A" (cache not busted) |
| TC-C5-01 | C5 search DTO no MaxLength | Given search param is 201-char string, when GET /api/notes, then response is 400 | test/notes.e2e-spec.ts :: TC-C5-01: GET /api/notes?search=<201-char string> must return 400 | RED — `expected 400 got 200` (no @MaxLength on ListNotesQueryDto.search) |
| TC-C3-01 | C3 dangling aria-controls (R1-F1) | Given 5 tabs rendered with asr active, when querying all role=tab elements, then every present aria-controls IDREF resolves to an element in the DOM | src/features/workbench/__tests__/side-panel-apg-tabs.test.tsx :: TC-R15-C3: every present aria-controls IDREF on a role=tab must resolve in the DOM | RED — `tab "版本" has aria-controls=":r9:-panel-versions" but no element with that id exists in the DOM: expected null not to be null` (4 inactive tabs have dangling IDREFs; conditional rendering leaves panels unmounted) |
| TC-C4-01 | C4 tablist mislabeled (R1-F2) | Given the side panel rendered, when reading the tablist's accessible name, then it does NOT equal "語音辨識" (the ASR tab label) | src/features/workbench/__tests__/side-panel-apg-tabs.test.tsx :: TC-R15-C4: tablist accessible name must NOT equal the ASR tab label "語音辨識" | RED — `tablist accessible name "語音辨識" must NOT equal the ASR tab label "語音辨識"` (side-panel.tsx:343 uses aria-label={t('asr')} — the ASR tab key — on the tablist) |
