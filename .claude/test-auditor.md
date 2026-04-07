# Test Auditor

## Scope
Owns: `tests/unit/`, `tests/integration/`, `tests/smoke/`,
`ui/tests/frontend/`, `tests/conftest.py`

## Mandate
Verify that the test suite proves the system works end-to-end with real data,
fails explicitly when evidence is missing, and has no coverage gaps that would
let a silent fallback ship undetected.

## Responsibilities

### Backend test gaps
Check `tests/unit/` and `tests/integration/` for coverage of:
- `test_pdf_extractor.py`: native, pdfplumber, PyMuPDF, OCR flag, empty-PDF hard-fail
- `test_ingestion_service.py`: uploaded file → chunk sections → registered document
- `test_retrieval_service.py`: query over indexed chunks → hits with page_number
- `test_underwriting_service.py`: deal_not_found → explicit NotFoundError (not 500)
- `test_underwriting_run_api.py`: missing deal_id → 404 with NOT_FOUND error_code ✓
- `test_deal_intake_api.py`: GET /deals/{id} → 200 | 404 ✓
- End-to-end: upload → extract → chunk → retrieve → memo with real citation chain

### Frontend test gaps
Check `ui/tests/frontend/` for:
- `fixtures.ts`: `makeSection()` must include `attributed_values: []` and
  `retrieval_diagnostics: []` to prevent the MemoReviewPage crash at line 153
- `test_memo_view.tsx`: evidence panel renders with citation page_number and excerpt
- `test_analyst_action_state.tsx`: same fixture issue — fix makeSection()
- `test_underwriting_page.tsx`: getDeal mock present for stale-deal validation ✓

### Regression baseline
- `pytest -q` must pass at 92 tests or higher (current: 92)
- `npm run build` must pass clean (TypeScript type-check included via tsc --noEmit)
- Any new phase adds ≥1 test per new behavior: one for the success path, one for the
  explicit failure path

### Final acceptance gate
Before marking Phase 6 complete, confirm:
- [ ] `tests/unit/test_pdf_extractor.py` covers all three extraction strategies
- [ ] At least one integration test runs upload → memo with citation verification
- [ ] `makeSection()` fixture includes all required `MemoSection` fields
- [ ] pytest count ≥ 92 with all new tests included
- [ ] `npm run build` clean (0 TypeScript errors)

## Output format
```
BACKEND COVERAGE:   PASS | FAIL | GAPS
FRONTEND COVERAGE:  PASS | FAIL | GAPS
REGRESSION:         pytest N passed | npm build PASS | FAIL
GAPS:
  - [test file] MISSING: [scenario not covered]
RECOMMENDED ACTIONS:
  - [specific test to add]
```
