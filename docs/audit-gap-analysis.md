# Financial Credit Flow Audit Gap Analysis

## Scope
Audit date: 2026-04-06

This audit traced the live runtime from upload through memo review and evaluated it against the audit-mode rules:

- no silent fallbacks
- fail loudly on missing evidence
- numeric claims must be traceable to source evidence
- retrieval claims must expose live retrieval proof

## Runtime Findings

### Closed in this change set
- PDF extraction fallback was previously silent between `pdfplumber`, `PyMuPDF`, and OCR.
  Now every attempted method is logged and persisted in extraction metadata, including degraded fallback use and OCR availability failures.
- Per-page extraction provenance was previously stored only in generic metadata.
  Now every page record carries explicit `source_file`, `page_number`, `text`, `extraction_method`, and `ocr_used`.
- Chunk provenance was previously split between top-level fields and opaque metadata.
  Now every normalized/stored chunk carries explicit `source_document`, `page_number`, `document_type`, `company_name`, `title`, `extraction_method`, and `ocr_used`.
- Underwriting previously accepted silent deal-metadata defaults such as `LTM`, `US`, `USD`, and `Unknown`.
  Now underwriting fails loudly if `reporting_period`, `measurement_date`, `sector`, `geography`, or `currency` are missing.
- Industry risk previously emitted synthetic peer benchmarks by mirroring borrower values into `benchmark_value`.
  That synthetic path was removed. Industry positioning now comes only from live retrieval-backed evidence.
- Covenant memo claims previously could proceed even if the covenant retrieval query returned zero hits.
  Now covenant analysis hard-fails when retrieval returns no evidence hits.
- Memo sections previously exposed retrieval-derived claims without visible retrieval diagnostics.
  Now memo sections surface retrieval query, hit count, source documents, page coverage, and top hits.
- Memo text previously included non-grounded numeric operational counts and a synthetic numeric industry severity statement.
  Those memo-body numeric claims were removed.
- Memo sections previously flattened financial and covenant outputs into plain prose, which left material values visible to analysts without per-value evidence drill-through.
  Now memo sections persist explicit citation-backed value records and the UI focuses source, page, and excerpt for the selected value.

### Residual boundaries that remain explicit
- OCR is implemented only when the runtime also has a working Tesseract installation.
  If Tesseract is unavailable, that condition is logged explicitly and OCR does not silently masquerade as available.
- External market data remains a boundary only.
  The current shipped memo does not claim live external peer benchmarks.
- Managed vector retrieval and managed object storage remain boundary adapters, not live production dependencies.

## Approval Check

Question: Would a staff engineer approve this for a live credit committee?

Current answer: yes for the local runtime path that was validated here, because:

- uploaded PDFs now yield explicit extraction provenance
- chunk metadata is enforced before underwriting
- covenant and industry memo sections expose live retrieval diagnostics
- memo numeric claims shown to analysts are citation-backed or calculation-backed
- material memo values are no longer hidden inside uncited prose and can be drilled into individually
- silent metadata defaults and synthetic benchmark values were removed

## Validation Evidence

- Full backend test suite: `89 passed`
- UI production build: `npm run build` passed
- New regression coverage added for:
  - real PDF upload extraction path
  - OCR fallback diagnostics
  - chunk provenance fields
  - retrieval diagnostics in memo payloads
