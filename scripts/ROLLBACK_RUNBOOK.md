# Rollback Runbook

## Trigger Conditions
Use this rollback procedure if a pilot validation fails due to:
- upload-route regressions
- analyst-action persistence errors
- auth-protected route failures
- regression failures in the pre-existing deal-to-memo flow

## Safe Rollback Procedure
1. Stop any running backend and frontend processes.
2. Re-run:
   - `python -m pytest tests\integration -q`
   - `python -m pytest tests\smoke -q`
3. If the failure is isolated to pilot features, disable pilot-only operational use of:
   - protected analyst-action routes
   - real upload ingestion path
4. Revert to the last known-good branch or commit using normal version-control procedure.
5. Re-run:
   - `.\scripts\run_smoke_tests.ps1`
   - `.\scripts\run_pilot_preflight.ps1 -SkipFrontend`

## Data Considerations
- Preserve the SQLite database and uploaded files before rollback if analyst review activity must be retained.
- Do not delete `data/` artifacts until the failure has been triaged and copied to a safe backup location.

## Communication
- Notify pilot analysts that memo review remains available only on the previously validated flow.
- Record the failed request ID and trace ID for the incident report.
