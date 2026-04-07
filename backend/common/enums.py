"""Canonical enums shared across contracts and configuration."""

from __future__ import annotations

from enum import Enum


class EnvironmentName(str, Enum):
    """Supported runtime environments."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class DocumentType(str, Enum):
    """Supported source document categories."""

    AUDITED_FINANCIALS = "audited_financials"
    MANAGEMENT_PRESENTATION = "management_presentation"
    CREDIT_AGREEMENT = "credit_agreement"
    COMPLIANCE_CERTIFICATE = "compliance_certificate"
    MARKET_REPORT = "market_report"
    INTERNAL_MEMO = "internal_memo"
    OTHER = "other"


class DocumentLifecycleStatus(str, Enum):
    """Lifecycle states for registered documents."""

    REGISTERED = "REGISTERED"
    NORMALIZED = "NORMALIZED"


class CovenantStatus(str, Enum):
    """Normalized covenant compliance states."""

    COMPLIANT = "COMPLIANT"
    WARNING = "WARNING"
    BREACH = "BREACH"
    NOT_TESTABLE = "NOT_TESTABLE"


class RiskSeverity(str, Enum):
    """Normalized severity scale for risk findings."""

    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskTrend(str, Enum):
    """Normalized directional trend for risk findings."""

    IMPROVING = "IMPROVING"
    STABLE = "STABLE"
    DETERIORATING = "DETERIORATING"
    UNCERTAIN = "UNCERTAIN"


class StorageBackendKind(str, Enum):
    """Supported development-time storage backends."""

    IN_MEMORY = "in_memory"
    FILE_BACKED = "file_backed"
    SQLITE = "sqlite"
    POSTGRES_COMPATIBLE = "postgres_compatible"


class ApplicationHealthStatus(str, Enum):
    """Health states surfaced by the API transport layer."""

    OK = "ok"
    DEGRADED = "degraded"


class DealLifecycleStatus(str, Enum):
    """Lifecycle states for deal intake records."""

    RECEIVED = "RECEIVED"
    READY_FOR_UNDERWRITING = "READY_FOR_UNDERWRITING"


class WorkflowStatus(str, Enum):
    """Lifecycle states for underwriting workflow execution."""

    CREATED = "CREATED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class MemoStatus(str, Enum):
    """Lifecycle states for persisted memo artifacts."""

    DRAFT = "DRAFT"
    FINAL = "FINAL"


class ApiErrorCode(str, Enum):
    """Stable error codes returned by the FastAPI transport layer."""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    RATE_LIMITED = "RATE_LIMITED"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    STORAGE_ERROR = "STORAGE_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AnalystDecision(str, Enum):
    """Supported analyst decision actions over memo artifacts."""

    ACCEPT = "ACCEPT"
    EDIT = "EDIT"
    REJECT = "REJECT"


class AnalystSubjectType(str, Enum):
    """Supported analyst action subject scopes."""

    MEMO = "MEMO"
    MEMO_SECTION = "MEMO_SECTION"
    CRITIC_FINDING = "CRITIC_FINDING"


class ActorRole(str, Enum):
    """Roles supported by the pilot-grade auth scaffold."""

    ANALYST = "analyst"
    ADMIN = "admin"
    VIEWER = "viewer"
    SYSTEM = "system"


class AuthMode(str, Enum):
    """Authentication boundary modes supported by the runtime."""

    DISABLED = "disabled"
    STATIC_TOKEN = "static_token"
    SESSION_TOKEN = "session_token"
    HYBRID = "hybrid"


class UploadStorageBackendKind(str, Enum):
    """Uploaded-object storage backends supported by the runtime."""

    LOCAL_DISK = "local_disk"
    PROVIDER_BOUNDARY = "provider_boundary"


class RetrievalBackendKind(str, Enum):
    """Retrieval backend modes supported by the runtime."""

    LOCAL = "local"
    PROVIDER_BOUNDARY = "provider_boundary"
    VECTOR_PROVIDER = "vector_provider"
