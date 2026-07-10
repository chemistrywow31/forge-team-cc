# Fix Cases — cddn postship-A (Batch A backend)

## GAPS
(none — all three defects covered)

## Registry

| TC-id | Defect | Scenario (G/W/T) | Test file::name | Status |
|-------|--------|-------------------|-----------------|--------|
| TC-C1-01 | C1 CJK $text regression | Given note title "王小明流年運勢", when searching "流年", then results contain the note | test/notes.e2e-spec.ts :: TC-C1-01: searching CJK substring "流年" returns the note whose title contains it | RED — `expect(ids).toContain(cjkNoteId)` fails; ids=[] (empty — $text english analyser treats entire CJK title as one token) |
| TC-C2-01 | C2 reorder stale cache | Given tree cached (cat-A first), when reorderCategories puts cat-B first, then next findAllCategoriesTree within TTL returns cat-B first | src/config-items/config-items.service.spec.ts :: TC-C2-01: tree returned after reorderCategories reflects the new order | RED — `expect(after[0].title).toBe('Cat B')` fails; received "Cat A" (cache not busted) |
| TC-C5-01 | C5 search DTO no MaxLength | Given search param is 201-char string, when GET /api/notes, then response is 400 | test/notes.e2e-spec.ts :: TC-C5-01: GET /api/notes?search=<201-char string> must return 400 | RED — `expected 400 got 200` (no @MaxLength on ListNotesQueryDto.search) |
