# Memo Auditor

## Scope
Owns: `backend/services/memo_assembly_service.py`, `backend/schemas/memo.py`,
`backend/agents/financial_analyst/`, `backend/agents/covenant_compliance/`,
`backend/agents/industry_risk/`, `backend/agents/critic_qa/`,
`backend/agents/orchestrator/`

## Mandate
Verify that every claim in a credit memo is backed by a citation with:
source document, page number, and excerpt. No synthetic defaults.
No numeric claims without retrieval evidence.

## Responsibilities

### Schema audit — `schemas/memo.py`
- `CreditMemoPayload`: every section must use `MemoSection`
- `MemoSection`: must include `attributed_values: list[MemoAttributedValue]`
  and `citations: list[MemoCitation]`
- `MemoAttributedValue`: must include `value_id`, `label`, `value`, `citations`
- `MemoCitation`: must include `document_id`, `page_number`, `excerpt`
  (none of these fields may be null on a shipped memo)

### Assembly audit — `memo_assembly_service.py`
- Confirm assembly reads from agent-extracted outputs, not hardcoded defaults
- Confirm `MemoAttributedValue` records are built from `RetrievalDiagnostic` hits
- Confirm each assembled section's `citations` list is non-empty when evidence exists
- Identify any code path that sets `placeholder_output=True` and confirm it logs
  the reason explicitly

### Agent output audit
- `financial_analyst`: revenue, EBITDA, leverage — each must have a citation
- `covenant_compliance`: covenant grid values — each must cite the source covenant doc
- `industry_risk`: qualitative positioning only — confirm no synthetic peer benchmarks
- `critic_qa`: issues must reference `affected_fields` and `citations` from the memo

### Test coverage
- Memo assembly from real retrieved outputs: all sections non-empty, all attributed
- Citation completeness: no section ships with `citations=[]` when docs were uploaded
- Placeholder detection: `placeholder_output=True` triggers explicit warning in response

## Output format
```
SCHEMA STATUS:    PASS | FAIL
ASSEMBLY STATUS:  PASS | FAIL
CITATION STATUS:  PASS | FAIL
FINDINGS:
  - [file:line] ISSUE: [description]
RECOMMENDED ACTIONS:
  - [specific change needed]
```
