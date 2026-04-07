# Architecture

## Purpose
CreditFlow automates commercial credit underwriting through typed contracts, deterministic evidence handling, modular agents, an enterprise analyst workspace, and a multi-tenant runtime that is locally validated while remaining explicit about which cloud-scale integrations are still boundaries.

## Implemented Layers

### Contract Layer
- `backend/schemas/`
- `backend/common/`
- `backend/config/`
- `agents/base/`
- `agents/tools/base/`

This layer remains the source of truth for backend, agent, tool, and transport contracts.

### Ingestion Layer
- `backend/ingestion/models.py`
- `backend/ingestion/pipeline.py`
- `backend/ingestion/service.py`
- `backend/ingestion/upload_store.py`

Implemented:
- structured source-document normalization
- multipart upload handling
- local uploaded-object storage
- multi-strategy PDF extraction with explicit fallback diagnostics
- optional OCR extraction when the runtime has Tesseract available
- provider-backed uploaded-object storage boundary with in-memory provider validation

Deferred:
- managed OCR/runtime provisioning guarantees
- live cloud object-storage client

### Retrieval Layer
- `backend/retrieval/models.py`
- `backend/retrieval/service.py`
- `backend/retrieval/local_adapter.py`
- `backend/retrieval/provider_adapter.py`
- `backend/retrieval/vector_adapter.py`

Implemented:
- citation-ready local retrieval over normalized sections
- metadata filtering
- retrieval diagnostics surfaced into memo review
- scalable vector-provider boundary with a local in-memory provider

Deferred:
- live managed vector or hybrid retrieval backend

### Agent Layer
- `agents/orchestrator/`
- `agents/financial_analyst/`
- `agents/covenant_compliance/`
- `agents/industry_risk/`
- `agents/critic_qa/`

This layer remains deterministic and local. It is still not a claim of production underwriting logic.

Important distinction:
- financial and covenant outputs are document-grounded and citation-backed
- industry risk uses live document retrieval for evidence and does not fabricate peer benchmark numbers
- external market data remains a boundary and is not presented as live production evidence

### Runtime Backend Layer
- `backend/api/`
- `backend/services/`
- `backend/storage/`

Phase 8 capabilities:
- request-scoped tenant binding
- signed-session auth boundary
- RBAC and tenant override enforcement
- request rate limiting
- tenant-aware persistence
- Postgres-compatible relational adapter boundary

### Frontend Layer
- `ui/src/layouts/`
- `ui/src/services/`
- `ui/src/components/`
- `ui/src/features/`

Implemented:
- TailwindCSS visual system for dense enterprise UI primitives
- enterprise sidebar plus top-status workspace shell
- portfolio dashboard with seeded borrower watchlist and live local workflow overlays
- dedicated portfolio, borrowers, runs, documents, and alerts views
- borrower detail workspace
- upload and run page backed by real multipart upload and underwriting endpoints
- memo review workspace with value-level evidence drill-through, retrieval diagnostics, critic panel, and persisted analyst actions
- local workspace persistence for navigation continuity where list endpoints are not yet exposed by the backend

Important distinction:
- frontend portfolio and borrower lists are seeded locally and overlaid with live runtime artifacts
- memo retrieval, uploads, underwriting runs, and analyst actions are backed by real backend endpoints
- material memo values are rendered from explicit citation-backed records; system confidence badges remain operational metadata, not source-document claims

### Evaluation Layer
- `evals/datasets/`
- `evals/metrics/`
- `evals/runners/`

Still local and deterministic. It is a release and production-boundary validation surface, not a production benchmark system.

### Infrastructure Scaffold Layer
- `infra/terraform/`
- `infra/cloud_run/`

Phase 8 adds a production-stack scaffold describing Cloud SQL, object storage, vector retrieval, and session-secret wiring. It is still not an apply-validated production deployment.

## Repository Ownership Model
```text
creditflow-intelligence-platform/
|-- backend/
|   |-- api/         # FastAPI transport, auth, RBAC, request guards, dependency container
|   |-- common/      # cross-cutting primitives, auth/tenant context, tracing, logging
|   |-- config/      # validated runtime config
|   |-- ingestion/   # normalization and uploaded-object handling
|   |-- retrieval/   # local retrieval and scalable provider boundaries
|   |-- schemas/     # canonical typed contracts
|   |-- services/    # runtime coordination and analyst-action persistence
|   |-- storage/     # adapter contract, repositories, and storage implementations
|   `-- main.py
|-- agents/          # agents and tools
|-- evals/           # local evaluation
|-- infra/           # scaffolded deployment assets only
|-- scripts/         # runbooks and validation wrappers
|-- tests/           # unit, integration, smoke, frontend wrappers
`-- ui/              # analyst-facing frontend
```

## Code-Level Boundaries

### API Boundary
`backend/api/` owns:
- HTTP routes
- request and response models
- auth enforcement
- RBAC and tenant override checks
- request guards
- request, trace, actor, and tenant context binding

Routes may call services. Routes do not own normalization, persistence, retrieval, or underwriting logic.

### Auth And Tenancy Boundary
`backend/api/auth/` owns:
- session token issuance and validation
- bootstrap token validation
- RBAC policy
- tenant override policy

`backend/common/auth.py` owns:
- the neutral `AuthenticatedActor` contract and actor context

`backend/common/tenancy.py` owns:
- request-scoped tenant context used by services and storage

Implemented:
- signed session manager
- hybrid auth mode
- static bootstrap tokens for local and pilot compatibility
- RBAC enforcement

Deferred:
- real identity provider integration
- secret rotation
- session revocation and audit federation

### Service Boundary
`backend/services/` owns:
- deal intake
- uploaded document registration to a deal
- workflow identity and lifecycle
- agent orchestration
- memo assembly
- memo retrieval
- analyst action persistence

Services do not own HTTP parsing, auth parsing, infrastructure provisioning, or storage backend selection.

### Storage Boundary
`backend/storage/base.py` is the canonical persistence contract.

Implemented adapters:
- `InMemoryStorageAdapter`
- `FileBackedStorageAdapter`
- `SQLiteStorageAdapter`
- `PostgresCompatibleStorageAdapter`

Important distinction:
- SQLite is real and durable enough for single-instance developer and pilot modes.
- The Postgres-compatible adapter is production-shaped and locally tested through SQLite compatibility mode.
- The repository does not claim live PostgreSQL deployment validation.

### Upload Boundary
`backend/ingestion/upload_store.py` owns uploaded-object persistence.

Implemented:
- filesystem-backed local uploaded-object store
- provider-backed uploaded-object store boundary
- in-memory provider for local validation of externalized uploads
- persisted extraction provenance per page with explicit `extraction_method` and `ocr_used`

Deferred:
- live cloud object storage client
- guaranteed managed OCR availability

### Retrieval Boundary
`backend/retrieval/local_adapter.py` is the implemented local retrieval backend.
`backend/retrieval/vector_adapter.py` is the scalable vector-provider boundary.

This is deliberate:
- local retrieval is real today
- vector-provider retrieval is a tested boundary, not a claim of live managed search

## Runtime Flows

### Tenant-Aware Deal Intake
1. `POST /api/v1/deals`
2. request, trace, actor, and tenant context bind in middleware
3. `DealIntakeService` optionally registers structured source documents
4. the deal persists under the active tenant

### Externalizable Upload Path
1. `POST /api/v1/deals/{deal_id}/documents/uploads`
2. auth boundary validates the actor and tenant
3. upload bytes persist through the configured uploaded-object store
4. `DocumentIngestionService.register_uploaded_document(...)` normalizes the file into a document record
5. the deal record updates with uploaded-object and document identifiers

### Underwriting Run
1. `POST /api/v1/underwriting/runs`
2. `UnderwritingService` verifies the tenant-scoped deal exists and has registered documents
3. `RunManagementService` creates workflow IDs and trace-linked runtime metadata
4. `AgentOrchestrationService` executes the deterministic agent graph
5. extracted outputs and memo persist through the storage boundary
6. the response returns structured memo plus critic output, including citation-backed memo values for drill-through review

### Memo Review And Analyst Action
1. `GET /api/v1/memos/{memo_id}`
2. `MemoService` returns tenant-scoped memo payload, critic assessment, and persisted analyst actions
3. `POST /api/v1/memos/{memo_id}/analyst-actions`
4. auth boundary validates the actor and RBAC
5. `AnalystActionService` persists the decision and optional edit payload

## Configuration Model
Configuration is resolved by:
1. loading `config.yaml`
2. applying supported env overrides
3. validating into `ApplicationConfig`

Phase 8 adds:
- session auth settings
- tenant header configuration
- request guard configuration
- relational database URL
- upload storage backend selection
- vector-provider retrieval selection
- OTEL service name

## Observability
Implemented:
- structured logging
- request IDs
- trace IDs
- workflow ID enrichment
- actor and tenant enrichment
- extraction attempt diagnostics
- retrieval query diagnostics surfaced to memo review

Boundary-only:
- OTLP endpoint config remains a runtime export boundary until a live exporter is wired and validated

## Infra Reality Check

### Implemented
- pilot deployment shape for backend and frontend Cloud Run services
- production-stack scaffold documenting Cloud SQL, object storage, vector retrieval, and session-secret wiring
- local and production-readiness validation scripts

### Not Claimed
- apply-validated production Terraform
- managed database durability proof
- live object storage or vector backend wiring
- automated rollback tooling beyond runbooks

## Real Versus Future Production

### Real Today
- local and pilot runtime
- tenant-aware persistence and retrieval boundaries
- signed session manager and RBAC
- multipart upload path
- real PDF upload extraction with explicit provenance
- persistent analyst actions
- retrieval diagnostics visible in memo review
- click-to-source memo value drill-through for material financial, covenant, and mitigant values
- full backend regression surface

### Future Production
- live IdP integration
- live PostgreSQL deployment
- live object storage provider
- live vector database integration
- guaranteed OCR runtime or managed OCR service
- governed production underwriting policy
