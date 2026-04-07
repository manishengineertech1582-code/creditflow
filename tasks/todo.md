# Financial Credit Flow Audit Plan

## Memory Stack Setup
- [completed] PLAN: inspect the existing repo guidance and decide which parts belong in static policy versus dynamic memory files
- [completed] IMPLEMENT: replace the damaged legacy `CLAUDE.md` with a static constitution and add `primer.md`, `memory.ps1`, and a versioned Windows-safe `.githooks/post-commit`
- [completed] TEST: execute `memory.ps1` and review the generated live context output
- [completed] VALIDATE: confirm the repo still has a clean memory-stack split between static rules, dynamic state, live git context, and commit logging
- [completed] HARDEN: keep the hook versioned under `.githooks` so it can be shared safely instead of hiding setup in `.git/hooks`
- [completed] DOCUMENT: record the operating decision and handoff expectations in `primer.md` and `tasks/lessons.md`

## Memory Stack Review Note
- 2026-04-06: Created a Windows-native four-layer memory stack for the repo. `CLAUDE.md` is now static and ASCII-clean, `primer.md` holds dynamic session state, `memory.ps1` surfaces live git context before each session, and `.githooks/post-commit` provides a versioned commit-log hook that can be enabled with `git config core.hooksPath .githooks`.

## Hotfix: Underwriting Workflow Lock Integrity
- [completed] PLAN: inspect the underwriting page state machine, upload controls, and submit hook against the live screenshot showing an active workflow with editable controls
- [completed] IMPLEMENT: lock form, upload, and metadata controls across all active submission phases and prevent duplicate in-flight submissions in the hook
- [completed] TEST: add frontend regression coverage proving controls are disabled while documents upload and the workflow banner is active
- [completed] VALIDATE: rerun the underwriting page suite and full production-readiness validation to confirm no workflow regressions
- [completed] HARDEN: ensure upload controls, staged-file editing, and clear/remove actions all respect the same active-workflow boundary
- [completed] DOCUMENT: record the workflow integrity lesson so future changes preserve single-flight underwriting execution

## Hotfix Review Note
- 2026-04-06: Fixed a workflow integrity bug on the underwriting page. During `creating_deal` and `uploading_documents`, the UI still allowed edits and duplicate submission attempts even though the page showed `Executing underwriting workflow`. The screen is now fully locked for all active submission phases, the hook coalesces duplicate submit calls into the same in-flight promise, and regression coverage plus the full readiness suite both passed.

## Active Fix: Preliminary Status and Skipped Analyses
- [completed] PLAN: trace the memo status banner, underwriting intake flow, covenant skip signaling, and existing deal reuse path before editing
- [completed] IMPLEMENT: add structured skipped-analysis metadata to the memo contract, render named skipped analyses plus required document types in the memo banner, and surface a non-blocking underwriting pre-submit warning
- [completed] TEST: add frontend and integration coverage for missing covenant documents, actionable memo status rendering, and submission-time warning logging
- [completed] VALIDATE: confirm a covenant-document-missing package stays preliminary, keeps covenant analysis skipped, and shows the exact required upload types before and after submission
- [completed] HARDEN: avoid false warnings when an existing deal already contains covenant documents and keep skipped-analysis behavior explicit instead of inferred from prose alone
- [completed] DOCUMENT: record the structured skip contract and the analyst-facing warning behavior in the lessons log and final handoff

## Active Fix Review Note
- 2026-04-06: Added explicit `skipped_analyses` records to memo payloads, rendered covenant-document gaps directly in the memo status banner, warned before underwriting submission when the effective deal scope lacks covenant documents, and recorded that warning in borrower activity at submission time. Validation: targeted backend/frontend suites passed, `python -m pytest -q` passed with 95 tests, and `npm run build` passed.

## Hotfix: Unexpected Underwriting Submission Failure
- [completed] PLAN: reproduce the live HCA submission failure, capture the real stack trace, and verify the persisted deal/document state before patching
- [completed] IMPLEMENT: make underwriting agent selection explicit for the registered document packet, add structured orchestration failure logging, and remove opaque frontend error fallback behavior
- [completed] TEST: add backend and frontend regression coverage for new-deal submission with audited-financials-only intake plus structured API error propagation
- [completed] VALIDATE: rerun the HCA-style upload and underwriting path to prove deal creation persists, the graph executes with a non-null deal_id, and warnings are explicit when covenant evidence is unavailable
- [completed] HARDEN: ensure skipped-analysis paths are visible in workflow warnings and memo output instead of raising generic graph failures
- [completed] DOCUMENT: record the root cause, runtime evidence, and the explicit degraded-mode contract in the lessons log and closeout notes

## Hotfix Review Note
- 2026-04-06: Reproduced the HCA annual-report submission failure against the live backend and via local service execution. Exact exception: `AgentExecutionError` from `agents/covenant_compliance/interface.py` because the new deal packet contained only `audited_financials`, so covenant analysis had no credit agreement or compliance certificate in scope.
- 2026-04-06: Verified the shipped fix path against the live backend after reload. The HCA annual-report flow now creates a new deal, uploads the PDF, executes `financial_analyst -> industry_risk -> critic_qa`, persists a memo, and surfaces the explicit covenant skip warning instead of failing the graph.

## Phase 1 Audit
- [completed] PLAN: trace upload -> storage -> parse -> chunk -> retrieve -> memo runtime path
- [completed] IMPLEMENT: capture gap analysis and runtime path map in repo docs
- [completed] TEST: reproduce current behavior with targeted tests or fixtures
- [completed] VALIDATE: confirm every identified gap with code evidence and runtime evidence
- [completed] HARDEN: convert silent fallback paths into explicit failures or diagnostics
- [completed] DOCUMENT: summarize findings, risks, and approved next actions

## Phase 2 Extraction
- [completed] PLAN: review current PDF extraction strategies, dependency coverage, and storage schema
- [completed] IMPLEMENT: add multi-strategy extraction with per-page provenance and hard-fail on empty extraction
- [completed] TEST: cover native, layout-aware, and OCR extraction paths
- [completed] VALIDATE: verify extracted page records preserve source, page number, text, method, and OCR flag
- [completed] HARDEN: emit explicit logs and failures for degraded extraction
- [completed] DOCUMENT: record what extraction modes are real versus unavailable

## Phase 3 Chunking
- [completed] PLAN: inspect chunk builder and metadata propagation
- [completed] IMPLEMENT: require grounded chunk metadata for every chunk and hard-fail on zero chunks
- [completed] TEST: cover chunk metadata completeness and zero-chunk failure
- [completed] VALIDATE: verify extracted page data flows into chunk metadata unchanged
- [completed] HARDEN: add guardrails against synthetic or missing metadata
- [completed] DOCUMENT: record chunk schema and invariants

## Phase 4 Retrieval
- [completed] PLAN: trace retrieval usage during memo generation and analyst workflows
- [completed] IMPLEMENT: enforce live retrieval diagnostics and evidence coverage for claims
- [completed] TEST: cover retrieval hit diagnostics, page coverage, and no-evidence failure
- [completed] VALIDATE: prove memo generation consumes retrieved evidence, not placeholders
- [completed] HARDEN: fail memo generation when retrieval evidence is absent
- [completed] DOCUMENT: record retrieval observability and live wiring status

## Phase 5 Memo + UI
- [completed] PLAN: audit memo payloads and UI rendering for synthetic defaults and uncited claims
- [completed] IMPLEMENT: require drillable citations for every material claim and number
- [completed] TEST: cover memo citation rendering and claim rejection without evidence
- [completed] VALIDATE: confirm analyst-visible source page and excerpt for each claim
- [completed] HARDEN: remove hardcoded defaults and synthetic values from shipped paths
- [completed] DOCUMENT: update architecture/UI docs to match real behavior only

## Phase 6 Test + Release
- [completed] PLAN: identify the minimum test and logging matrix required for release
- [completed] IMPLEMENT: add structured logs for every pipeline stage and fill test gaps
- [completed] TEST: run targeted backend and UI validation suites
- [completed] VALIDATE: check the pre-ship list against runtime evidence
- [completed] HARDEN: close residual gaps that a staff engineer would reject
- [completed] DOCUMENT: write release notes on what is real, simulated, and blocked

## Review Note
- 2026-04-06: Audit-mode change set completed with explicit extraction diagnostics, grounded chunk provenance, retrieval diagnostics in memo review, removal of silent underwriting defaults, and regression validation across backend plus UI build.

## Phase 5 Continuation: Citation-First Output
- [completed] PLAN: trace how memo assembly flattens structured agent outputs into uncited prose and where the UI loses per-value evidence linkage
- [completed] IMPLEMENT: add citation-backed memo value records and wire memo UI clicks to focused source evidence
- [completed] TEST: add backend and frontend coverage for value-level citation output and evidence drill-through
- [completed] VALIDATE: prove memo values expose source, page, and excerpt without relying on section-level heuristics
- [completed] HARDEN: remove uncited numeric prose from shipped memo sections that now have drillable value records
- [completed] DOCUMENT: record the citation-first output path and the remaining explicit boundaries

## Phase 5 Review Note
- 2026-04-06: Phase 5 continuation completed. Material memo values now ship as explicit citation-backed records, the memo UI focuses the evidence drawer on the selected value, raw numeric prose was removed from financial/covenant/mitigant summaries, targeted frontend evidence interaction tests passed, backend regression suite remained green, and OCR remains an explicit runtime boundary only.

## Phase 6 Hotfix: Underwriting Submission Failure
- [in_progress] PLAN: reproduce the new-deal HCA underwriting failure, capture the real exception beneath the generic UI message, and trace deal creation -> upload -> graph execution in the live backend
- [pending] IMPLEMENT: scope default agent execution to the registered document set, preserve explicit agent failures at the API boundary, and add structured underwriting/orchestration failure logging with deal and document context
- [pending] TEST: add regression coverage for annual-report-only new-deal submission success, explicit agent warnings, and surfaced validation errors when covenant analysis is explicitly requested without covenant documents
- [pending] VALIDATE: rerun the HCA flow against the live backend path and confirm the workflow completes with a non-null deal_id plus explicit warnings instead of a hidden graph crash
- [pending] HARDEN: surface degraded workflow scope in the UI and ensure skipped analysis is visible in workflow warnings and memo sections
- [pending] DOCUMENT: record the root cause, fix rationale, and lessons from partial document-scope underwriting execution

## Active Fix: Unexpected Underwriting Submission Failure
- [completed] PLAN: trace the live HCA submission path from deal intake to graph execution and prove the exact exception with a local stack trace
- [in_progress] IMPLEMENT: adapt default agent planning and memo assembly so audited-financial-only runs degrade explicitly instead of crashing, and add structured orchestration failure logging without swallowing the root cause
- [pending] TEST: add regression coverage for new-deal upload plus underwriting when covenant source documents are absent by default and for explicit covenant-agent requests that must still fail loudly
- [pending] VALIDATE: rerun the HCA-equivalent submission path and confirm deal creation, upload, graph execution, warning surfacing, and memo persistence
- [pending] HARDEN: preserve explicit warnings for skipped unsupported agents and log exception type, function, deal_id, borrower_id, and source paths on orchestration failures
- [pending] DOCUMENT: capture the root cause, degraded-mode contract, and validation evidence in tasks/lessons.md and final handoff

## Active Fix Review Note
- 2026-04-06: Exact failure identified. The backend returns `Unhandled application error: AgentExecutionError`, but the raw root cause is `Covenant compliance requires a credit agreement or compliance certificate. Underwriting stopped because no covenant source document is in scope.` This occurs after new deal creation and PDF upload succeed for deal `deal_8d6cbe15da9a45639b3f75b7ddb512c4`.

## Active Fix: Underwriting Submission Failure
- [completed] PLAN: trace the live HCA underwriting submission from route -> deal intake -> document upload -> orchestration -> memo assembly
- [completed] IMPLEMENT (diagnosis): reproduce the failure with the staged HCA PDF and identify the exact exception before any code changes
- [pending] TEST: add regression coverage for a new-deal run with only audited financials so default agent resolution stays explicit and non-fatal
- [pending] VALIDATE: rerun the HCA-like submission path and confirm the workflow completes with a non-null deal_id and explicit warnings instead of a generic failure
- [pending] HARDEN: add structured logging with exception type, message, function, deal_id, borrower_id, and document storage paths for orchestration failures
- [pending] DOCUMENT: record the root cause, the explicit degraded-mode behavior, and the guardrails added for analyst visibility

## Active Fix Notes
- 2026-04-06: Exact exception reproduced from the staged HCA annual report path: `AgentExecutionError` from `agents/covenant_compliance/interface.py` because the new deal contained only `audited_financials` and the default workflow still invoked `covenant_compliance`, which requires a `credit_agreement` or `compliance_certificate`.
