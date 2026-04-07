# Cloud Run Notes

This folder documents the intended Cloud Run deployment shape for CreditFlow backend and frontend services.

## Phase 8 Reality
- local runtime remains the only fully validated execution mode in this repository
- tenant-aware auth, relational storage, upload storage, and retrieval provider boundaries now exist in code
- production Cloud Run topology is still scaffold-only

## Recommended Cloud Shape
- backend on Cloud Run behind a managed session secret
- Cloud SQL PostgreSQL backing `backend/storage/postgres_adapter.py`
- managed object storage backing `backend/ingestion/upload_store.py`
- managed vector retrieval backing `backend/retrieval/vector_adapter.py`
- frontend on Cloud Run or static hosting with backend base URL and tenant-aware auth headers

## Caveats
- local SQLite and local upload storage remain valid for developer and pilot-boundary validation only
- this repo does not yet prove multi-instance cloud durability
- IAM hardening, private networking, and rollout automation remain follow-up work
