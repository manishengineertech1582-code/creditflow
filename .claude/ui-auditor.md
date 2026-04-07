# UI Auditor

## Scope
Owns: `ui/src/features/memo/MemoReviewPage.tsx`,
`ui/src/components/CitationPanel.tsx`, `ui/src/components/CitationList.tsx`,
`ui/src/components/EvidencePanel.tsx`, `ui/src/components/CriticPanel.tsx`,
`ui/src/features/underwriting/UnderwritingRunPage.tsx`,
`ui/src/hooks/useUnderwritingRun.ts`, `ui/src/services/workspace.ts`

## Mandate
Verify that the analyst UI surfaces source evidence for every material value.
No numeric claim without a drillable citation. No stale session state that
silently sends phantom IDs to the backend.

## Responsibilities

### Evidence drill-through audit — `MemoReviewPage.tsx`
- Confirm `MemoAttributedValue` records are rendered in each section
- Confirm clicking a value sets `focusedValueId` and opens the evidence panel
- Confirm `EvidencePanel` or `CitationPanel` displays: `document_id`, `page_number`,
  `excerpt`, and `file_name` for the focused value's citations
- Confirm `attributed_values` is never accessed without a null check (fixes known
  crash in test_memo_view.tsx at line 153)

### Session state audit — `workspace.ts` + `UnderwritingRunPage.tsx`
- Confirm `latestDealId` from localStorage is validated against the backend on page load
  via `client.getDeal(dealId)` before being used as `existingDealId`
- Confirm stale deal IDs (404 from backend) result in `validatedExistingDealId = null`
  so the next submit creates a new deal
- Confirm the run context message reflects `validatedExistingDealId`, not the raw
  workspace value

### Test coverage gaps
- `MemoReviewPage.tsx:153`: `activeSection.attributed_values` crashes when fixture
  `makeSection()` in `tests/frontend/fixtures.ts` omits `attributed_values` and
  `retrieval_diagnostics` — this is a pre-existing failure that must be fixed
- Evidence panel: test that clicking a value opens citations with page_number and excerpt
- Stale deal ID: test that 404 on getDeal clears existingDealId before submit

## Output format
```
EVIDENCE DRILL-THROUGH: PASS | FAIL
SESSION STATE:          PASS | FAIL
TEST COVERAGE:          PASS | FAIL
FINDINGS:
  - [file:line] ISSUE: [description]
RECOMMENDED ACTIONS:
  - [specific change needed]
```
