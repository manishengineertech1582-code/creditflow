# Runtime Path Map

## Upload -> Memo

1. `POST /api/v1/deals/{deal_id}/documents/uploads`
2. `backend/api/routers/documents.py`
3. `backend/services/deal_intake_service.py`
4. `backend/ingestion/service.py`
5. `backend/ingestion/upload_store.py`
6. `backend/ingestion/pdf_loader.py`
   - PDF strategy order: `pdfplumber -> PyMuPDF -> OCR`
   - every attempt is logged and persisted in `extraction_metadata.attempted_methods`
7. `backend/ingestion/pipeline.py`
   - extracted pages become grounded chunks with explicit provenance fields
8. `backend/storage/document_repository.py`
   - normalized document and section citations persist
9. `POST /api/v1/underwriting/runs`
10. `backend/services/underwriting_service.py`
    - rejects missing documents, empty chunks, or incomplete chunk provenance
11. `backend/services/agent_orchestration_service.py`
    - rejects missing underwriting metadata instead of defaulting it
12. `agents/orchestrator/interface.py`
13. specialist agents
    - `financial_analyst`: document-grounded numeric extraction + calculation traces
    - `covenant_compliance`: document-grounded thresholds + live retrieval diagnostics
    - `industry_risk`: live retrieval-backed industry evidence, no synthetic peer benchmark metrics
    - `critic_qa`: evidence and consistency review + retrieval diagnostics
14. `backend/services/memo_assembly_service.py`
    - assembles memo only from citation-backed artifacts
    - attaches section-level retrieval diagnostics where retrieval is part of the claim path
    - emits value-level citation records for material financial, covenant, and mitigant outputs
15. `GET /api/v1/memos/{memo_id}`
16. `ui/src/features/memo/MemoReviewPage.tsx`
17. `ui/src/components/CitationPanel.tsx`
    - clicking a memo value focuses its supporting citations
    - shows source, page, excerpt, plus retrieval query, hit count, source docs, page coverage, and top hits

## Hard-Fail Gates

- upload bytes empty
- PDF extraction produces no text
- normalization produces zero sections
- normalized text is empty
- chunk provenance is incomplete
- deal metadata required for underwriting is missing
- covenant retrieval returns zero hits
- memo assembly receives no citation-backed evidence
- memo section that depends on retrieval has no retrieval diagnostics or only zero-hit diagnostics
