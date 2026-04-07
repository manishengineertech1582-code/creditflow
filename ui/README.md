# CreditFlow Analyst UI

This frontend is the enterprise analyst workspace for CreditFlow Intelligence Platform. It is typed directly against the live backend transport models and now uses a TailwindCSS-based desktop shell designed to feel like real analyst software rather than a startup dashboard.

## Primary Screens
- portfolio dashboard with KPI cards, borrower watchlist, and recent activity
- dedicated portfolio, borrower directory, runs, documents, and alerts views
- borrower detail workspace with latest documents, runs, and analyst actions
- upload and run page with real multipart document staging and deterministic demo packet support
- memo review workspace with structured memo sections, evidence panel, critic findings, and persisted analyst actions

## UX Model
- fixed analyst sidebar with `Dashboard`, `Portfolio`, `Borrowers`, `Runs`, `Documents`, and `Alerts`
- persistent top bar with environment, system status, user, tenant, and time
- dense dark panels tuned for credit analytics workflows
- sticky analyst action bar in the memo workspace

## Data Model Notes
- uploads, underwriting runs, memos, and analyst actions are backed by live backend endpoints
- borrower watchlist and dashboard portfolio rows are seeded locally and overlaid with live runtime results because the backend does not yet expose portfolio list endpoints
- local workspace state is persisted in browser storage to keep navigation and recent activity coherent across refreshes

## Local Development
Start the backend first from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Then start the frontend:

```powershell
cd ui
npm install
npm run dev
```

The Vite dev server proxies `/api/*` requests to `http://127.0.0.1:8000`.

For Phase 7 protected upload and analyst-action routes, you can set:

```powershell
$env:VITE_API_AUTH_TOKEN="pilot-analyst-token"
$env:VITE_API_TENANT_ID="tenant_default"
```

or place the values in [ui/.env.example](C:/Users/manis/Downloads/Production-Project/creditflow-intelligence-platform/ui/.env.example) as `VITE_API_AUTH_TOKEN` and `VITE_API_TENANT_ID`.

For multi-tenant validation, the backend also ships `tenant-alpha-analyst-token` and `tenant-beta-analyst-token`. The frontend client will forward the configured tenant header automatically.

## Validation
```powershell
cd ui
npm run test
npm run build
```
