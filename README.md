# CreditFlow Intelligence Platform

CreditFlow Intelligence Platform is a staged commercial credit underwriting system with typed contracts, deterministic local agents, a runnable backend, and an enterprise-style analyst workspace. The repository remains explicit about what is locally validated versus what is still a boundary for future managed infrastructure.

## Current Repository State

### Implemented
- canonical Pydantic contracts in `backend/schemas/`
- shared runtime primitives in `backend/common/`
- validated YAML plus env config loading in `backend/config/`
- deterministic local ingestion, retrieval, tools, and agents
- FastAPI runtime in `backend/api/`
- document-backed memo generation in `backend/services/`
- tenant-aware storage models and adapters
- durable SQLite adapter and Postgres-compatible relational adapter boundary
- multipart document upload with local and provider-backed object-store boundaries
- persistent analyst actions
- signed-session auth boundary plus static-token bootstrap mode
- RBAC and tenant override enforcement
- structured logging, trace propagation, and request guards
- deterministic local evaluation runner
- React + TypeScript + TailwindCSS analyst UI in `ui/`
- enterprise analyst shell with dashboard, portfolio, borrowers, runs, documents, alerts, borrower detail, upload and run, and memo review views in `ui/src/features/`
- production-readiness validation script in `scripts/run_production_readiness.ps1`

### Production-Boundary, Not Fully Production-Validated
- Postgres-compatible relational adapter
- provider-backed upload storage
- vector-provider retrieval adapter
- signed session management
- Terraform production stack scaffold
- OpenTelemetry endpoint wiring in config

### Still Deferred
- production credit policy logic
- OCR-heavy parsing
- live identity provider integration
- live managed object storage client
- live PostgreSQL deployment validation
- live vector DB integration
- cloud rollout automation and live rollback orchestration

## Runtime Surfaces

### Backend Endpoints
- `GET /api/v1/health`
- `GET /api/v1/version`
- `POST /api/v1/deals`
- `POST /api/v1/deals/{deal_id}/documents/uploads`
- `POST /api/v1/underwriting/runs`
- `GET /api/v1/memos/{memo_id}`
- `POST /api/v1/memos/{memo_id}/analyst-actions`
- `GET /api/v1/memos/{memo_id}/analyst-actions`

### Auth And Tenancy
- bootstrap static tokens remain available for local and pilot compatibility
- signed session tokens are implemented through `backend/api/auth/session_manager.py`
- tenant scope is derived from the authenticated actor and optional admin tenant override header
- protected write routes continue to enforce auth

Default local bootstrap headers:
- `Authorization: Bearer pilot-analyst-token`
- `X-CreditFlow-Tenant-ID: tenant_default` (optional for the default tenant)

Multi-tenant test headers:
- `Authorization: Bearer tenant-alpha-analyst-token`
- `Authorization: Bearer tenant-beta-analyst-token`

## Local And Production-Boundary Execution

### Backend
```powershell
python -m uvicorn backend.main:app --reload
```

### Frontend
```powershell
cd ui
npm install
npm run dev
```

The UI now supports:
- persistent enterprise sidebar and top bar shell
- portfolio dashboard with seeded borrower watchlist and live workflow overlays
- dedicated portfolio, borrower directory, runs, documents, and alerts views
- borrower detail workspace
- real upload plus underwriting run flow
- memo review workspace with evidence panel, critic panel, and persisted analyst actions

### Smoke And Readiness
```powershell
.\scripts\run_smoke_tests.ps1
.\scripts\run_production_readiness.ps1
```

## Suggested Multi-Tenant Validation Flow
1. Create a deal with `POST /api/v1/deals` using a tenant-specific auth header.
2. Upload a document with `POST /api/v1/deals/{deal_id}/documents/uploads`.
3. Run underwriting with `POST /api/v1/underwriting/runs`.
4. Fetch the memo with `GET /api/v1/memos/{memo_id}`.
5. Confirm a different tenant receives `404` for the same memo.
6. Persist analyst review with `POST /api/v1/memos/{memo_id}/analyst-actions`.
7. Re-fetch the memo and confirm analyst actions remain attached.

## Validation

### Backend
```powershell
python -m pytest -q
python -m pytest tests/integration -q
python -m pytest tests/smoke -q
python -m compileall backend agents tests evals
python -m evals.runners.smoke_eval_runner
```

### Frontend
```powershell
cd ui
npm install
npm run test
npm run build
```

## What Is Real Versus Boundary-Only

### Real Today
- local runtime and UI
- enterprise analyst workflow shell backed by live runtime endpoints
- document-backed memo flow
- tenant-aware persistence models
- durable SQLite adapter
- Postgres-compatible relational adapter exercised in SQLite compatibility mode
- multipart upload path
- provider-backed upload and vector boundaries exercised with local in-memory providers
- persistent analyst actions
- RBAC and tenant override enforcement
- full backend regression surface

### Boundary-Only Or Not Yet Validated Live
- signed session auth as a full enterprise identity solution
- provider-backed upload storage as a live cloud object-store client
- vector-provider retrieval as a live managed search backend
- Terraform production stack as a proven apply-ready deployment
- underwriting recommendation logic as governed production risk policy

## Key Documents
- [ARCHITECTURE.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/ARCHITECTURE.md)
- [PROGRESS.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/PROGRESS.md)
- [.agent/plans/0.existing-codebase-audit.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/.agent/plans/0.existing-codebase-audit.md)
- [.agent/plans/11.phase-8-multi-tenant-production-readiness.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/.agent/plans/11.phase-8-multi-tenant-production-readiness.md)
- [scripts/PILOT_RUNBOOK.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/scripts/PILOT_RUNBOOK.md)
- [scripts/ROLLBACK_RUNBOOK.md](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/scripts/ROLLBACK_RUNBOOK.md)
