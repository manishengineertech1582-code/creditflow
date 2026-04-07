# CreditFlow Primer

Last updated: 2026-04-06
Owner: session handoff
Rule: rewrite this file at the end of every working session.

## How to use this file
- Read after `CLAUDE.md` at the start of a session.
- Keep it dynamic and concise.
- Replace stale notes rather than appending endless history.

## Completed This Session
- Installed the memory stack scaffolding for this repo:
  - static `CLAUDE.md`
  - dynamic `primer.md`
  - Windows-native `memory.ps1`
  - versioned `.githooks/post-commit`
- Hardened the memo flow so stale memo IDs are removed from workspace state after
  a backend restart returns `404 Not Found`.
- Locked the underwriting screen during all active submission phases to prevent
  duplicate runs and mid-flight form edits.

## Current State

### Audit status
- Phase 1 through Phase 6 grounding work is implemented in the repo.
- Uploaded annual-report-only runs now degrade explicitly when covenant source
  documents are missing instead of crashing silently.
- Memo output is citation-first and evidence can be inspected in the UI.

### Backend/runtime reality
- Local development still defaults to `in_memory` runtime storage.
- After a backend restart, old deal and memo IDs disappear unless a persistent
  backend is configured.
- OCR fallback depends on Tesseract being installed on PATH.
- This project currently lives inside a larger git root at `C:/Users/manis`.

### Frontend/runtime reality
- Memo pages now clear stale local memo references on `404`.
- Underwriting form controls now lock across `creating_deal`,
  `uploading_documents`, and `running_underwriting`.
- HCA annual report flow works as a preliminary review with explicit covenant
  skip warnings when no credit agreement or compliance certificate is uploaded.

## Active Blockers
- Persistent storage is still needed if sessions must survive backend restarts.
- Covenant testing still requires actual covenant source documents.
- Any future memo number regression should be treated as a grounding blocker.

## Key Decisions
- Keep `CLAUDE.md` static. Dynamic state belongs in `primer.md`.
- Use PowerShell, not Bash, for the repo memory script on Windows.
- Use a versioned `.githooks/post-commit` hook and enable it with
  the project-aware hook path from the git root when nested.
- Prefer explicit degraded-mode warnings over synthetic memo output.

## Next Steps
1. Enable the versioned hook locally. In the current nested-repo layout, run:
   `git -C C:/Users/manis config core.hooksPath Downloads/Production-Project/creditflow-intelligence-platform/.githooks`
2. Run `powershell -ExecutionPolicy Bypass -File .\memory.ps1` before each new
   session and paste the output into the opening prompt.
3. If long-lived memo URLs are required, move local runtime storage off
   `in_memory`.
4. Continue validating annual report plus covenant document packages with real
   evidence traces.

## Validation Evidence
- Underwriting page regression suite passed after workflow-lock hardening.
- Full production-readiness suite passed after the stale memo and workflow-lock
  fixes.
- Grounding audit changes remain in place for extraction, retrieval, memo, and
  UI evidence display.
