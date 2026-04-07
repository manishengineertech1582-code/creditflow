Trace the full pipeline for a single uploaded file: upload → parse → chunk → retrieve → memo claim.

File: $ARGUMENTS (file path, uploaded_object_id, or document_id)

**Step 1 — Locate the uploaded object**
- Find the file in `backend/storage/` (uploaded_object_repository) by name or ID.
- Confirm the file exists on disk or in the in-memory store.
- Report: `uploaded_object_id`, `deal_id`, `borrower_id`, `file_name`, `content_type`.

**Step 2 — Trace extraction**
- Find the corresponding `StoredDocumentRecord` for this upload.
- Read `document.sections` — each section is a grounded chunk.
- For each section, verify:
  - `text` is non-empty (not whitespace, not a placeholder)
  - `page_number` is set (not null)
  - `extraction_method` is recorded (`pdfplumber`, `pdfminer`, `ocr`, `plain_text`)
  - `source_document` maps to the uploaded file
  - `document_type` is set
- If any section fails: report `EXTRACTION GAP: section_id → missing field`.
- If `sections` is empty: report `HARD FAILURE: zero chunks extracted from this file`.

**Step 3 — Trace retrieval**
- Find any workflow that used this document (`deal_id` match in `run_repository`).
- In the workflow's memo output, look for `retrieval_diagnostics` in each section.
- For this document's `document_id`, confirm it appears in `source_document_ids` for
  at least one retrieval diagnostic.
- Report: which sections queried this document, hit count, and top excerpt.
- If the document never appears in retrieval diagnostics: report `RETRIEVAL GAP: document was not consulted`.

**Step 4 — Trace memo claims**
- Find memo sections where this document's chunks were cited.
- For each cited `MemoCitation`, confirm: `document_id`, `page_number`, `excerpt` are present.
- Report each citation found: `section → page_number → excerpt[:80]`.
- If no citations reference this document: report `CITATION GAP: document contributed no citations`.

**Step 5 — Summary**
Output a one-line verdict per stage:
```
UPLOAD:     ✓ / ✗  [detail]
EXTRACTION: ✓ / ✗  [N sections, methods used]
RETRIEVAL:  ✓ / ✗  [N hits across M sections]
CITATIONS:  ✓ / ✗  [N citations in memo]
```
A document that passes all four stages is fully grounded. Any ✗ is a traceability gap.
