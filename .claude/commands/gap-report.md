Analyze the current codebase state and write a gap analysis to tasks/todo.md.

Scope: $ARGUMENTS (optional — specific phase, file, or concern; defaults to full audit)

**Step 1 — Scan for silent fallbacks**
Search the following for any path that returns synthetic, hardcoded, or placeholder output
instead of failing loudly:
- `backend/ingestion/pdf_loader.py` — extraction fallback chains
- `backend/ingestion/pipeline.py` — chunking and section building
- `backend/retrieval/` — retrieval adapters and local adapter
- `backend/services/memo_assembly_service.py` — memo construction
- `backend/agents/` — agent implementations
- `backend/api/routers/underwriting.py` and `services/underwriting_service.py`

For each silent fallback found, record:
```
SILENT FALLBACK: [file:line] → [what it returns instead of failing]
```

**Step 2 — Scan for uncited claims**
- Run `/citation-check` mentally against the memo schema in `backend/schemas/memo.py`.
- Identify any memo field that is text-only with no citation binding.
- Mark as `CITATION GAP` if the field carries a factual claim with no `MemoAttributedValue` record.

**Step 3 — Scan for missing tests**
Check `tests/unit/` and `tests/integration/` for coverage of:
- Zero-chunk extraction failure
- OCR fallback logging
- Retrieval diagnostics in memo output
- Missing deal_id → explicit 404 (not 500)
- Upload to persisted chunk to retrieval hit to memo citation — end-to-end
For each gap: record `TEST GAP: [scenario] → [no test found]`.

**Step 4 — Check validation loop**
- Confirm `.claude/settings.local.json` has hooks for `pytest -q` and `npm run build`.
- If missing: record `LOOP GAP: validation hook not wired for [step]`.

**Step 5 — Write report**
Append to `tasks/todo.md` under a new heading:
```
## Gap Report — [today's date]
### Silent Fallbacks
[list]
### Citation Gaps
[list]
### Test Gaps
[list]
### Validation Loop Gaps
[list]
### Priority Order
1. [highest risk gap]
2. ...
```
Append to `tasks/lessons.md`:
```
- [date]: Gap report run. [N] silent fallbacks, [N] citation gaps, [N] test gaps found.
```
