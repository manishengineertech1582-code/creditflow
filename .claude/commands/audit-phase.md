Run a full audit phase in strict order. Do not skip steps. Do not mark a step complete without proof.

Phase: $ARGUMENTS

Execute the following sequence for the named phase. Each step must be completed before the next begins.

**PLAN**
- Read the relevant source files before writing any code.
- Trace the full runtime path: upload → storage → parse → chunk → retrieve → memo.
- Identify every silent fallback, synthetic value, and ungrounded claim.
- Write the plan to `tasks/todo.md` under the phase heading.
- Stop here and confirm the plan before continuing.

**IMPLEMENT**
- Make the minimum change that closes the identified gap.
- Maximum 2–3 files per change. Tight diffs.
- No speculative improvements. No refactors unless they are the fix.
- If deal creation is needed before a run, add it explicitly — never generate IDs client-side.

**TEST**
- Run `pytest -q` — must pass at existing count or higher.
- Run `npm run build` — must pass clean.
- Add one targeted test per new behavior: exact failure path and exact success path.
- For citation gaps: add a test that fails when evidence is absent.

**VALIDATE**
- Show the runtime path from input to output with evidence at each stage.
- For extraction: confirm extracted page records contain source, page_number, text, method, ocr_used.
- For retrieval: confirm query, hit_count, source_document_ids, page_coverage are present in the memo.
- For memo: confirm every numeric claim has a citation with source doc, page, and excerpt.
- For UI: confirm the analyst can drill to source page + excerpt from every material value.

**HARDEN**
- Convert every silent fallback discovered in VALIDATE into an explicit failure or diagnostic.
- Remove synthetic defaults that produce plausible-but-ungrounded output.
- Log at every stage: extraction, chunking, retrieval, memo assembly.
- The 404 rule: if a deal/memo/document is not found, fail loudly — never silently create a placeholder.

**DOCUMENT**
- Update `tasks/todo.md` — mark each step `[completed]`.
- Append a review note with date, what changed, what is real, and what remains blocked.
- Append a lesson to `tasks/lessons.md` — one concrete lesson per phase.
- Update the Phase Status table in `CLAUDE.md`.
- Ask: *Would a staff engineer approve this for a live credit committee?* If no, identify what is still missing.
