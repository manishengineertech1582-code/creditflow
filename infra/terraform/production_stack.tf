/*
Production rollout scaffold for CreditFlow.

This module intentionally documents the target production shape without claiming
that the repository has validated live cloud provisioning end to end.
*/

locals {
  production_runtime_env = {
    STORAGE_BACKEND            = "postgres_compatible"
    DATABASE_URL               = "postgresql://<cloud-sql-user>:<password>@/<database>?host=/cloudsql/<instance-connection-name>"
    UPLOAD_BACKEND_KIND        = "provider_boundary"
    OBJECT_STORAGE_PROVIDER_NAME = "gcs"
    OBJECT_STORAGE_PREFIX      = "creditflow-production"
    RETRIEVAL_BACKEND_KIND     = "vector_provider"
    RETRIEVAL_PROVIDER_NAME    = "vertex_vector_search"
    AUTH_MODE                  = "hybrid"
    AUTH_ALLOW_STATIC_TOKEN_FALLBACK = "false"
    OTEL_SERVICE_NAME          = "creditflow-backend"
  }
}

/*
Target production topology:
- Cloud Run backend with per-request tenant and session headers
- Cloud SQL for PostgreSQL backing the relational storage adapter
- Cloud Storage backing uploaded document objects
- provider-backed vector retrieval boundary
- Secret Manager for session secrets and bootstrap credentials

This file is a scaffold and does not yet define a validated apply-ready module.
Expand it alongside environment-specific variable, IAM, networking, and secret wiring.
*/
