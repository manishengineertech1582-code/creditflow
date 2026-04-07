Summarize the completed phase so the next session can pick up exactly where this one ended.

Phase completed: $ARGUMENTS

Write a handoff document that answers five questions for the next engineer:

**1. What was the starting state?**
- Which silent fallbacks existed before this phase?
- Which test count was the floor (pytest -q baseline)?
- Which UI or backend behaviors were synthetic vs. real?

**2. What changed?**
- List every file modified, with a one-line description of each change.
- For each change: was it a new behavior, a fixed fallback, a hardened failure, or a new test?
- Reference the diff conceptually (no need to reproduce full diffs).

**3. What was proven?**
- Runtime evidence that extraction, chunking, retrieval, or citations work end-to-end.
- Test results: exact passing count, exact new tests added, exact tests that cover new behavior.
- Build status: `npm run build` result.

**4. What is still explicitly blocked or out of scope?**
- List every known limitation that was not addressed in this phase.
- For each: is it a known environment boundary (e.g., no OCR), a deferred decision, or an open risk?
- Do not omit anything a credit committee would ask about.

**5. What does the next session need to do first?**
- Exact first action (e.g., "Run /gap-report to find remaining citation gaps").
- Which files to read before writing any code.
- Which tests to run to establish the baseline before any change.

**Output format**
Write this to `tasks/handoff-[phase-name].md`.
Append one line to `tasks/lessons.md`:
```
- [date]: Phase [name] handoff written. Next: [first action for next session].
```
Update `tasks/todo.md` — mark all completed steps `[completed]` and add a review note with date.
