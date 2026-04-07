# Pilot Runbook

## Goal
Run a pilot-grade local or single-instance environment with:
- durable SQLite metadata persistence
- real uploaded text-document ingestion
- protected analyst-action routes
- full backend and frontend validation before analyst use

## Preflight
1. Review `config.yaml` and confirm:
   - `auth.enabled: true`
   - `auth.mode: static_token`
   - `storage.development_backend: sqlite` for the pilot runtime you intend to exercise
2. Confirm the upload and SQLite directories exist or can be created.
3. Run:
   - `.\scripts\run_pilot_preflight.ps1`

## Start The Stack
1. Backend:
   - `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`
2. Frontend:
   - `cd ui`
   - `npm install`
   - `npm run dev`

## Pilot Auth Header
For protected routes, send:
- `Authorization: Bearer pilot-analyst-token`

Protected pilot routes:
- `POST /api/v1/deals/{deal_id}/documents/uploads`
- `POST /api/v1/memos/{memo_id}/analyst-actions`
- `GET /api/v1/memos/{memo_id}/analyst-actions`

## Suggested Smoke Flow
1. `POST /api/v1/deals` with `source_documents: []`
2. `POST /api/v1/deals/{deal_id}/documents/uploads` with a text file
3. `POST /api/v1/underwriting/runs`
4. `GET /api/v1/memos/{memo_id}`
5. `POST /api/v1/memos/{memo_id}/analyst-actions`
6. `GET /api/v1/memos/{memo_id}` and confirm the persisted action is returned

## Known Boundaries
- SQLite is durable for single-instance pilot use, not a multi-instance production store.
- Upload parsing is text-first. OCR-heavy parsing remains future work.
- Retrieval provider integration remains a boundary only. The local retrieval adapter is still the implemented runtime.
