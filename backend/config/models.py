"""Pydantic-backed configuration models for the CreditFlow foundation layer."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from backend.common.constants import (
    DEFAULT_API_HOST,
    DEFAULT_API_PORT,
    DEFAULT_API_PREFIX,
    DEFAULT_APPLICATION_NAME,
    DEFAULT_AUTH_HEADER_NAME,
    DEFAULT_AUTH_SESSION_TTL_SECONDS,
    DEFAULT_AUTH_SCHEME,
    DEFAULT_DATABASE_URL,
    DEFAULT_GCP_REGION,
    DEFAULT_LOCAL_STORAGE_DIRECTORY,
    DEFAULT_LOG_LEVEL,
    DEFAULT_MAX_RETRY_ATTEMPTS,
    DEFAULT_OBJECT_STORAGE_PREFIX,
    DEFAULT_OBJECT_STORAGE_PROVIDER,
    DEFAULT_RETRIEVAL_TOP_K,
    DEFAULT_RATE_LIMIT_REQUESTS,
    DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
    DEFAULT_SQLITE_DATABASE_PATH,
    DEFAULT_STORAGE_BACKEND,
    TENANT_ID_HEADER_NAME,
    DEFAULT_TIMEZONE,
    DEFAULT_UPLOAD_STORAGE_BACKEND,
    DEFAULT_UPLOADS_DIRECTORY,
)
from backend.common.enums import (
    ActorRole,
    AuthMode,
    EnvironmentName,
    RetrievalBackendKind,
    StorageBackendKind,
    UploadStorageBackendKind,
)


class ConfigModel(BaseModel):
    """Base model for configuration with strict validation defaults."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True, str_strip_whitespace=True)


class EnvironmentConfig(ConfigModel):
    """Application-level runtime configuration."""

    environment: EnvironmentName = Field(..., description="Runtime environment.")
    application_name: str = Field(
        default=DEFAULT_APPLICATION_NAME,
        description="Application name emitted into logs, metrics, and traces.",
    )
    log_level: str = Field(default=DEFAULT_LOG_LEVEL, description="Structured logging level.")
    timezone: str = Field(default=DEFAULT_TIMEZONE, description="Business-default timezone for operator displays.")


class APIConfig(ConfigModel):
    """HTTP transport and local development server configuration."""

    host: str = Field(default=DEFAULT_API_HOST, description="Interface address for local development serving.")
    port: int = Field(default=DEFAULT_API_PORT, ge=1, le=65535, description="Port for local development serving.")
    prefix: str = Field(default=DEFAULT_API_PREFIX, description="Mounted API prefix for versioned routes.")
    version: str = Field(default="v1", description="Semantic API version surfaced to clients.")
    docs_enabled: bool = Field(default=True, description="Whether Swagger and ReDoc docs are exposed.")
    rate_limit_enabled: bool = Field(
        default=True,
        description="Whether per-actor request rate limiting is enforced by the transport layer.",
    )
    rate_limit_max_requests: int = Field(
        default=DEFAULT_RATE_LIMIT_REQUESTS,
        ge=1,
        le=10000,
        description="Maximum requests allowed per rate-limit window.",
    )
    rate_limit_window_seconds: int = Field(
        default=DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
        ge=1,
        le=3600,
        description="Rolling window used for request rate limiting.",
    )


class GCPConfig(ConfigModel):
    """Google Cloud Platform configuration."""

    project_id: str = Field(..., description="GCP project identifier.")
    region: str = Field(default=DEFAULT_GCP_REGION, description="Primary deployment region.")
    service_account_email: str | None = Field(default=None, description="Workload identity service account.")
    kms_key_name: str | None = Field(default=None, description="Optional KMS key resource name.")


class ModelRoutingConfig(ConfigModel):
    """Model routing configuration for reasoning, synthesis, and embeddings."""

    primary_reasoning_model: str = Field(..., description="Primary reasoning model identifier.")
    secondary_synthesis_model: str = Field(..., description="Secondary or fallback synthesis model identifier.")
    embedding_model: str = Field(..., description="Embedding model identifier.")


class AgentInterfaceConfig(ConfigModel):
    """Declarative requirements for all agent implementations."""

    typed_class_required: bool = Field(default=True, description="Whether every agent must be a typed class.")
    plan_step_required: bool = Field(default=True, description="Whether the plan lifecycle step is mandatory.")
    validate_input_required: bool = Field(default=True, description="Whether validate_input must be implemented.")
    validate_output_required: bool = Field(default=True, description="Whether validate_output must be implemented.")
    idempotent_execution_required: bool = Field(default=True, description="Whether retries must be idempotent.")
    isolated_testability_required: bool = Field(default=True, description="Whether agents must be unit-testable.")


class AgentRuntimeConfig(ConfigModel):
    """Agent execution contract settings."""

    required: list[str] = Field(default_factory=list, description="Canonical agent names expected by the platform.")
    interface: AgentInterfaceConfig = Field(..., description="Shared interface requirements for all agents.")
    max_retry_attempts: int = Field(
        default=DEFAULT_MAX_RETRY_ATTEMPTS,
        ge=1,
        le=10,
        description="Maximum retry attempts allowed for agent invocations.",
    )


class RetrievalConfig(ConfigModel):
    """Retrieval configuration for the hybrid evidence layer."""

    strategy: str = Field(..., description="Named retrieval strategy.")
    backend_kind: RetrievalBackendKind = Field(
        default=RetrievalBackendKind.LOCAL,
        description="Active retrieval backend mode used by runtime services.",
    )
    dense_index_enabled: bool = Field(..., description="Whether dense retrieval is enabled.")
    keyword_index_enabled: bool = Field(..., description="Whether keyword retrieval is enabled.")
    section_aware_indexing: bool = Field(..., description="Whether retrieval is section-aware.")
    citation_required: bool = Field(..., description="Whether retrieval outputs must support citations.")
    provider_name: str | None = Field(default=None, description="Optional named retrieval provider.")
    provider_index_id: str | None = Field(default=None, description="Optional provider-specific index identifier.")
    provider_namespace: str | None = Field(
        default=None,
        description="Optional provider namespace or tenant partition for large-scale retrieval backends.",
    )
    default_top_k: int = Field(
        default=DEFAULT_RETRIEVAL_TOP_K,
        ge=1,
        le=100,
        description="Default maximum retrieval results for tool invocations.",
    )


class EvaluationConfig(ConfigModel):
    """Evaluation and release-gating configuration."""

    required_metrics: list[str] = Field(default_factory=list, description="Metrics required for release evaluation.")
    release_gate_required: bool = Field(..., description="Whether release gating is enforced.")


class ObservabilityConfig(ConfigModel):
    """Observability endpoint and signal configuration."""

    tracing_enabled: bool = Field(..., description="Whether tracing is enabled.")
    structured_logging_enabled: bool = Field(..., description="Whether structured logging is enabled.")
    metrics_enabled: bool = Field(..., description="Whether metrics emission is enabled.")
    otel_endpoint: str | None = Field(default=None, description="Optional OTLP collector endpoint.")
    otel_service_name: str | None = Field(default=None, description="Optional OpenTelemetry service name.")
    sentry_dsn: str | None = Field(default=None, description="Optional Sentry DSN.")


class StaticTokenConfig(ConfigModel):
    """Static token entry used by the pilot auth scaffold."""

    token: str = Field(..., description="Opaque bearer token.")
    actor_id: str = Field(..., description="Stable actor identifier associated with the token.")
    display_name: str = Field(..., description="Human-readable display name for the actor.")
    tenant_id: str = Field(..., description="Tenant identifier granted to the token holder.")
    roles: list[ActorRole] = Field(default_factory=list, description="Roles granted to the token holder.")


class AuthConfig(ConfigModel):
    """Authentication and authorization scaffold configuration."""

    enabled: bool = Field(default=False, description="Whether protected routes enforce authentication.")
    mode: AuthMode = Field(default=AuthMode.DISABLED, description="Authentication mode used by the runtime.")
    header_name: str = Field(default=DEFAULT_AUTH_HEADER_NAME, description="Header carrying the access token.")
    scheme: str = Field(default=DEFAULT_AUTH_SCHEME, description="Expected authorization scheme prefix.")
    tenant_header_name: str = Field(
        default=TENANT_ID_HEADER_NAME,
        description="Optional header used by privileged actors to target a specific tenant.",
    )
    session_ttl_seconds: int = Field(
        default=DEFAULT_AUTH_SESSION_TTL_SECONDS,
        ge=60,
        le=86400,
        description="Signed-session token lifetime in seconds.",
    )
    session_secret: str | None = Field(
        default=None,
        description="Signing secret for session-backed authentication modes.",
    )
    allow_static_token_fallback: bool = Field(
        default=True,
        description="Whether static bootstrap tokens are accepted when session auth is enabled.",
    )
    static_tokens: list[StaticTokenConfig] = Field(
        default_factory=list,
        description="Static token entries for local and pilot validation modes.",
    )


class StorageConfig(ConfigModel):
    """Storage and analytics configuration."""

    development_backend: StorageBackendKind = Field(
        default=DEFAULT_STORAGE_BACKEND,
        description="Active development storage backend used by local runtime services.",
    )
    local_data_directory: str = Field(
        default=DEFAULT_LOCAL_STORAGE_DIRECTORY,
        description="Local directory reserved for future file-backed development storage.",
    )
    sqlite_database_path: str = Field(
        default=DEFAULT_SQLITE_DATABASE_PATH,
        description="SQLite database path for the durable single-instance pilot adapter.",
    )
    database_url: str = Field(
        default=DEFAULT_DATABASE_URL,
        description="Database URL used by the Postgres-compatible relational adapter.",
    )
    uploads_directory: str = Field(
        default=DEFAULT_UPLOADS_DIRECTORY,
        description="Filesystem directory used for durable uploaded document objects in local and pilot modes.",
    )
    upload_backend_kind: UploadStorageBackendKind = Field(
        default=DEFAULT_UPLOAD_STORAGE_BACKEND,
        description="Uploaded-object storage backend used by the runtime.",
    )
    object_storage_provider_name: str = Field(
        default=DEFAULT_OBJECT_STORAGE_PROVIDER,
        description="Named uploaded-object storage provider.",
    )
    object_storage_prefix: str = Field(
        default=DEFAULT_OBJECT_STORAGE_PREFIX,
        description="Object-storage key prefix used by provider-backed upload stores.",
    )
    bigquery_dataset: str = Field(..., description="Primary BigQuery dataset.")
    document_bucket: str = Field(..., description="Document storage bucket.")
    artifact_bucket: str = Field(..., description="Artifact storage bucket.")
    vector_index_id: str = Field(..., description="Managed vector index identifier.")


class WorkflowConfig(ConfigModel):
    """Async workflow and idempotency configuration."""

    ingest_topic: str = Field(..., description="Pub/Sub topic for ingestion events.")
    analysis_topic: str = Field(..., description="Pub/Sub topic for analysis events.")
    hitl_topic: str = Field(..., description="Pub/Sub topic for HITL events.")
    dead_letter_topic: str | None = Field(default=None, description="Pub/Sub topic for dead-letter events.")
    idempotency_namespace: str = Field(..., description="Namespace for workflow idempotency keys.")


class ApplicationConfig(ConfigModel):
    """Root application configuration loaded from YAML plus environment overrides."""

    config_path: Path = Field(..., description="Resolved path from which the configuration was loaded.")
    environment: EnvironmentConfig = Field(..., description="Application runtime configuration.")
    api: APIConfig = Field(..., description="HTTP transport configuration.")
    gcp: GCPConfig = Field(..., description="GCP configuration.")
    model_routing: ModelRoutingConfig = Field(..., description="Model routing configuration.")
    agents: AgentRuntimeConfig = Field(..., description="Agent execution configuration.")
    retrieval: RetrievalConfig = Field(..., description="Retrieval configuration.")
    evaluation: EvaluationConfig = Field(..., description="Evaluation configuration.")
    observability: ObservabilityConfig = Field(..., description="Observability configuration.")
    auth: AuthConfig = Field(..., description="Authentication and authorization configuration.")
    storage: StorageConfig = Field(..., description="Storage configuration.")
    workflow: WorkflowConfig = Field(..., description="Workflow configuration.")
