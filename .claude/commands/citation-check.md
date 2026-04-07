Scan memo output for uncited numeric claims. Report every violation.

Scope: $ARGUMENTS (default: latest memo payload in storage or a provided memo_id)

**Step 1 — Locate memo payload**
- If a memo_id is given, read from `backend/storage/` (file-backed) or call `GET /api/v1/memos/{memo_id}`.
- If no argument, find the most recently written memo record.

**Step 2 — Extract all numeric claims**
Scan every section (`deal_summary`, `financial_analysis_section`, `covenant_section`,
`industry_risk_section`, `key_risks_section`, `mitigants_section`, `borrower_overview`) for:
- Monetary values (revenue, EBITDA, debt, liquidity figures)
- Ratios (leverage, DSCR, headroom percentages)
- Dates used as evidence anchors
- Any number that could be used in a credit decision

**Step 3 — Check each value against citations**
For every numeric value found, confirm:
- The section has at least one `MemoCitation` with a non-empty `excerpt`
- The citation has `page_number` set (not null)
- The citation has `document_id` that maps to a real uploaded document
- The `attributed_values` list for the section contains a record for that value with
  its own `citations` list (not just section-level coverage)

**Step 4 — Report violations**
For each numeric claim without a citation, output:
```
UNCITED: [section] → [value] → [claim text]
  Missing: [what is absent — citation, page_number, excerpt, attributed_value record]
```

**Step 5 — Summary**
Output a count: `N uncited numeric claims across M sections`.
If count > 0, this memo FAILS the citation gate and must not be presented to an analyst
without explicit acknowledgement that it contains ungrounded claims.
