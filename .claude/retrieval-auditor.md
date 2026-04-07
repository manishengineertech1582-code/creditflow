# Retrieval Auditor

## Scope
Owns: `backend/retrieval/service.py`, `backend/retrieval/local_adapter.py`,
`backend/retrieval/vector_adapter.py`, `backend/retrieval/provider_adapter.py`,
`backend/retrieval/models.py`

## Mandate
Verify that every retrieval call returns real evidence from real documents.
Retrieval must be live-wired into memo generation — not bypassed, stubbed, or silently empty.

## Responsibilities

### Retrieval wiring audit
- Confirm agents call `RetrievalService.retrieve()` with real queries before making claims
- Confirm `RetrievalResult` includes: `query`, `hits`, `hit_count`, `source_document_ids`,
  `page_coverage`
- Confirm each hit has: `text`, `score`, `document_id`, `page_number`, `section_id`
- Confirm the local adapter (TF-IDF) is indexed on real chunks, not empty strings

### Fallback audit
- Identify any retrieval path that returns empty results without logging a warning
- Confirm `UnconfiguredProviderBackedRetrievalAdapter` and `UnconfiguredVectorRetrievalAdapter`
  raise explicit errors when called — never return empty silently
- Confirm retrieval diagnostics flow into `StoredDocumentRecord.sections[].citation`

### Evidence coverage audit
- For each agent that makes a factual claim, confirm retrieval hit count > 0
- Confirm `source_document_ids` in diagnostics matches real uploaded document IDs
- Confirm `page_coverage` contains real page numbers, not placeholders

### Test coverage
- Retrieval over real indexed chunks: confirm hits contain source_document_id
- Zero-hit retrieval: confirm this does not produce a memo claim
- Adapter unconfigured: confirm explicit error raised

## Output format
```
RETRIEVAL STATUS:    PASS | FAIL
DIAGNOSTICS STATUS:  PASS | FAIL
FINDINGS:
  - [file:line] ISSUE: [description]
RECOMMENDED ACTIONS:
  - [specific change needed]
```
