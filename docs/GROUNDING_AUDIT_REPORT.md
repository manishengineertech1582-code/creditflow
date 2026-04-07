# Grounding Audit Report

## Executive Summary

This audit started from a critical failure mode: underwriting workflows could complete successfully even when uploaded PDFs had not been parsed into real text. In that state, the system produced plausible-looking memo outputs backed by deterministic synthetic values rather than source-document evidence. That behavior is not acceptable for a credit workflow, investor demo, auditor review, or credit committee setting.

The runtime has been hardened so the active underwriting path now requires:

- real extracted document text or page payloads
- persisted grounded chunks with page-level lineage
- retrieval hits backed by real section text
- memo claims backed by citations
- loud failures when the evidence contract is not satisfied

## Before vs After

### Before

- PDF uploads were stored, but native PDF extraction was not required.
- `backend/ingestion/pipeline.py` could synthesize financial values from a document signature.
- Retrieval returned sections even when no query terms matched.
- Memo assembly could fall back to generic top-level citations when artifact-level evidence was missing.
- A legacy orchestration planner still existed as a stubbed placeholder path.
- UI success could hide evidence failures.

### After

- `backend/ingestion/pdf_loader.py` performs multi-strategy extraction with explicit provenance.
- `backend/ingestion/upload_store.py` persists extracted pages, extracted text, extraction method, and OCR status.
- `backend/ingestion/pipeline.py` refuses to normalize documents without real extracted text or extracted pages.
- `backend/common/document_grounding.py` grounds numeric values directly from normalized document sections.
- Financial, covenant, and industry agents now fail when grounded evidence is missing.
- `backend/retrieval/local_adapter.py` only returns real query hits.
- `backend/services/memo_assembly_service.py` requires citation-backed artifacts.
- `backend/services/orchestration_service.py` is hard-disabled so no placeholder plan can be used accidentally.
- UI evidence drawers expose file name, page, extraction method, and confidence.

## Files Changed

- `backend/common/document_grounding.py`
- `backend/common/exceptions.py`
- `backend/ingestion/models.py`
- `backend/ingestion/pdf_loader.py`
- `backend/ingestion/pipeline.py`
- `backend/ingestion/service.py`
- `backend/ingestion/upload_store.py`
- `backend/retrieval/local_adapter.py`
- `backend/retrieval/models.py`
- `backend/schemas/memo.py`
- `backend/storage/models.py`
- `backend/services/agent_orchestration_service.py`
- `backend/services/memo_assembly_service.py`
- `backend/services/orchestration_service.py`
- `backend/services/run_management_service.py`
- `backend/services/underwriting_service.py`
- `agents/financial_analyst/interface.py`
- `agents/covenant_compliance/interface.py`
- `agents/industry_risk/interface.py`
- `agents/critic_qa/interface.py`
- `ui/src/components/CitationPanel.tsx`
- `ui/src/features/memo/MemoReviewPage.tsx`
- `ui/src/services/presentation.ts`
- `ui/src/services/types.ts`
- `scripts/export_extracted_sample.py`
- `scripts/run_grounding_e2e.py`

## Acceptance Gates

The hardened runtime is intended to enforce these gates:

- uploaded documents must produce extracted text or extracted pages
- normalized documents must produce grounded sections
- underwriting must stop when registered documents have zero sections
- retrieval must return matched evidence, not synthetic defaults
- memo sections must carry citations
- covenant outputs must not appear unless covenant evidence exists
- fallback execution must be surfaced explicitly or blocked

## Operational Validation

Validation performed during this audit:

- targeted backend grounding and underwriting tests
- broader backend integration and smoke slice
- targeted frontend memo and underwriting tests
- frontend production build

Additional operator tools:

- `scripts/export_extracted_sample.py`
- `scripts/run_grounding_e2e.py`

These tools can be used to export extracted JSON and prove whether required metrics are actually recoverable from the uploaded source documents before a memo is trusted.

## Remaining Constraints

- Annual reports can validate financial extraction, but they do not replace covenant documents.
- A full underwriting package still requires covenant evidence from a credit agreement or compliance certificate.
- OCR quality depends on Tesseract availability and document scan quality.
- Local development storage semantics still depend on the configured storage backend.

## Audit Outcome

The system has been moved away from "workflow appears correct" toward "workflow must be evidence-backed or fail." The critical false-positive path that allowed synthetic values to masquerade as document-backed underwriting has been removed from the active runtime.
