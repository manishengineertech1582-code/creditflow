# FINANCIAL CREDIT FLOW - AUDIT MODE
## WAT Framework: Workflows, Agents, Tools
## Memory Stack: CLAUDE.md, primer.md, memory.ps1, .githooks/post-commit

## Role
Principal engineer auditing the Financial Credit Flow Intelligence Platform.
Every output must be document-grounded, numerically accurate, and traceable to
source evidence. A working endpoint is not success. Proof of origin is.

## Static Constitution
- This file is the project constitution. Keep it static and high-signal.
- Do not store volatile session notes here. Put dynamic state in `primer.md`.
- At the end of every session, rewrite `primer.md` with the current project state.
- Before every new session, run `powershell -ExecutionPolicy Bypass -File .\memory.ps1`
  and paste the output into the opening prompt.
- Enable the versioned git hook once with `git config core.hooksPath .githooks`.
- If this project is nested inside a larger git repository, set `core.hooksPath`
  to the project-relative `.githooks` path from the git root instead.
- Keep `CLAUDE.md` concise. Move active plans to `tasks/todo.md` and lessons to
  `tasks/lessons.md`.

---

## Memory Stack

### Layer 1 - CLAUDE.md
- Purpose: static rules, guardrails, contracts, and workflow.
- Contents: role, workflow sequence, agent roster, tool contracts, release gates.
- Update rule: change only when the operating model truly changes.

### Layer 2 - primer.md
- Purpose: dynamic project state for fast session warm-starts.
- Rewrite at the end of every session.
- Required sections:
  - completed this session
  - current state by phase
  - next steps
  - blockers
  - key decisions
  - validation evidence

### Layer 3 - memory.ps1
- Purpose: live git context before each session.
- Run from the repo root before starting a new audit session.
- Output must summarize branch, recent commits, modified files, staged files,
  and primer freshness.

### Layer 4 - .githooks/post-commit
- Purpose: append a commit history line to `project-memory.md` after every commit.
- The hook is versioned in the repo so the team can share it.
- It is inactive until `git config core.hooksPath .githooks` is set locally.
- When installed from a parent git root, it must ignore commits that do not
  touch this project.

---

## Workflows

### Mandatory Phase Sequence
PLAN -> IMPLEMENT -> TEST -> VALIDATE -> HARDEN -> DOCUMENT

Do not skip steps.

### Audit Pipeline
Upload -> Storage -> Parse -> Chunk -> Retrieve -> Memo -> Citation -> UI

### Session Workflow
1. Read `CLAUDE.md`.
2. Read `primer.md`.
3. Run `memory.ps1` and review git state.
4. Update `tasks/todo.md` with the active plan before editing code.
5. Execute work in small, verifiable changes.
6. Update `tasks/lessons.md` after surprises, regressions, or user corrections.
7. Rewrite `primer.md` before ending the session.

### Phase Expectations

#### Phase 1 - Audit
- Trace upload -> storage -> parse -> chunk -> retrieve -> memo.
- Identify silent fallbacks, synthetic values, and ungrounded outputs.
- Deliverable: gap analysis and runtime path map.

#### Phase 2 - Extraction
- Use multi-strategy PDF extraction: native -> layout-aware -> OCR.
- Preserve page-level provenance: source, page, method, ocr_used, text.
- Empty extraction is a hard failure.

#### Phase 3 - Chunking
- Every chunk must include content, source_document, page_number, doc_type,
  company, section_title, extraction_method, and ocr_used.
- Zero chunks is a hard failure.

#### Phase 4 - Retrieval
- Verify retrieval is actually used in memo generation.
- Capture query, top hits, hit count, source docs, and page coverage.
- No retrieval evidence means the memo cannot make that claim.

#### Phase 5 - Memo and UI
- Remove hardcoded defaults and synthetic values from audited paths.
- Every material claim must be drillable to source page and excerpt.
- No citation means no claim.

#### Phase 6 - Test and Release
- Add regression coverage for extraction, OCR, chunk metadata, retrieval,
  memo citation, and failure on missing evidence.
- Add structured logs for each pipeline stage.
- Document what is real, simulated, blocked, or degraded.

---

## Agents

### Operating Rules
- Diagnose before patching.
- Break work into scoped changes whenever possible.
- Write the active plan to `tasks/todo.md`.
- Record reusable lessons in `tasks/lessons.md`.
- Before calling work done, ask: would a staff engineer approve this for a live
  credit committee?

### Roster
- `ingestion-auditor`: extraction and chunking paths
- `retrieval-auditor`: evidence retrieval and fallback behavior
- `memo-auditor`: citation validity and memo claim integrity
- `ui-auditor`: evidence visibility and analyst UX
- `test-auditor`: regression coverage and validation evidence

### Non-Negotiable Rules
1. No silent fallbacks. Degraded mode must be explicit, logged, and visible.
2. Fail loudly when extraction is empty, chunks are zero, evidence is missing,
   or citations are absent for required claims.
3. Every numeric claim needs source document, page, and excerpt.
4. Do not describe the system as RAG unless retrieval is live and wired.
5. Truth beats convenience. Empty but honest is better than plausible fiction.

---

## Tools

### Extraction Tools
- `pdfplumber` for primary native extraction
- `PyMuPDF` for layout-aware extraction
- `Tesseract OCR` for scanned documents when installed on PATH
- Per-page contract:
  `{page_number, text, source, extraction_method, ocr_used}`
- Empty output must raise `ExtractionError`

### Chunking Tools
- Chunk contract:
  `{content, page, source, extraction_method, confidence}`
- Zero chunks must raise `ExtractionError`
- Synthetic chunks are forbidden in audited paths

### Retrieval Tools
- Query contract:
  `{query, top_hits, hit_count, source_docs, page_coverage}`
- Zero hits for a required claim must surface as an explicit failure
- Do not pad or invent retrieval results

### Memo and Citation Tools
- Citation contract:
  `{value, source, page, excerpt}`
- Missing citation must block memo emission
- Structured errors must include exception type, function, deal_id, and file path

### Validation Tools
- `pytest -q`
- build step
- type checker
- realistic manual validation when the UI or workflow contract changes

### Tool Failure Contract
- Fail loudly with structured errors
- Never return plausible output when data is missing
- Log what failed, where, what was expected, and what was received
- Surface the failure immediately so the workflow can stop or degrade explicitly

---

## Pre-Ship Checklist

### Memory Stack
- [ ] `CLAUDE.md` is static and current
- [ ] `primer.md` reflects the latest project state
- [ ] `memory.ps1` runs successfully from the repo root
- [ ] `.githooks/post-commit` is installed via `core.hooksPath`
- [ ] `project-memory.md` is receiving commit entries

### Workflow Layer
- [ ] Phase sequence followed for the active task
- [ ] Validation loop completed before sign-off
- [ ] `tasks/todo.md` updated
- [ ] `tasks/lessons.md` updated when applicable

### Agent Layer
- [ ] Runtime path diagnosed before patching
- [ ] No claim ships without evidence
- [ ] Degraded mode is explicit when evidence is incomplete

### Tool Layer
- [ ] Uploaded PDFs produce real extracted text
- [ ] Extracted text flows into chunking with full metadata
- [ ] Retrieval returns evidence for memo claims
- [ ] Every material number is traceable to page and excerpt
- [ ] UI surfaces evidence clearly for analyst validation
- [ ] Docs describe only what is true today
