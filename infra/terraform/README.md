# Terraform Deployment Scaffold

This directory contains the rollout scaffold for CreditFlow Google Cloud deployment work. It now includes both the earlier pilot layout and the new Phase 8 production-boundary stack sketch.

## Implemented In Repo
- backend Cloud Run scaffold
- frontend Cloud Run scaffold
- pilot runtime environment wiring for auth, retrieval, uploads, and storage flags
- production-boundary stack notes in `production_stack.tf`

## Production-Boundary Intent
- `STORAGE_BACKEND=postgres_compatible`
- `UPLOAD_BACKEND_KIND=provider_boundary`
- `RETRIEVAL_BACKEND_KIND=vector_provider`
- hybrid auth with a session secret supplied from a managed secret source
- Cloud SQL, cloud object storage, and vector retrieval providers wired behind existing runtime adapters

## Not Validated In This Repo
- apply-ready production Terraform
- production network perimeter and private connectivity
- live Cloud SQL wiring
- live object storage wiring
- live vector search wiring
- CI/CD plan and apply automation

## Important Boundary
- The backend code now supports multi-tenant storage, signed-session auth, and provider-backed upload and retrieval boundaries.
- The Terraform scaffold does not claim that those integrations are live or production-validated.
- Use the runtime adapters and tests as the contract surface, then connect managed services under those boundaries in environment-specific IaC.
