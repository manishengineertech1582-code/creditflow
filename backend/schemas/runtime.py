"""API-facing runtime schemas built on top of the canonical Phase 1 contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from backend.common.constants import APPLICATION_VERSION, SCHEMA_VERSION_V1
from backend.common.enums import (
    ActorRole,
    AnalystDecision,
    AnalystSubjectType,
    ApiErrorCode,
    ApplicationHealthStatus,
    DealLifecycleStatus,
    EnvironmentName,
    MemoStatus,
    StorageBackendKind,
    WorkflowStatus,
)
from backend.common.time import utc_now
from backend.schemas.common import SourceDocumentRef, StrictModel
from backend.schemas.critic import CriticAssessmentPayload
from backend.schemas.memo import CreditMemoPayload
from backend.schemas.orchestration import OrchestrationPayload


class ApiErrorDetail(StrictModel):
    """Normalized field-level error surfaced by the transport layer."""

    field: str | None = Field(default=None, description="Normalized dotted field path, when available.")
    message: str = Field(..., description="Human-readable validation or runtime error message.")
    error_type: str | None = Field(default=None, description="Framework or domain error classification.")


class ApiErrorResponse(StrictModel):
    """Structured error response returned for all API failures."""

    error_code: ApiErrorCode = Field(..., description="Stable API error code.")
    message: str = Field(..., description="Top-level failure message.")
    request_id: str | None = Field(default=None, description="Correlated transport request identifier.")
    trace_id: str | None = Field(default=None, description="Correlated transport trace identifier.")
    details: list[ApiErrorDetail] = Field(default_factory=list, description="Optional normalized error details.")


class HealthResponse(StrictModel):
    """Health-check response for local development and smoke validation."""

    status: ApplicationHealthStatus = Field(..., description="Overall application health status.")
    application_name: str = Field(..., description="Configured application name.")
    environment: EnvironmentName = Field(..., description="Configured runtime environment.")
    api_version: str = Field(..., description="Exposed API version.")
    application_version: str = Field(default=APPLICATION_VERSION, description="Current backend application version.")
    storage_backend: StorageBackendKind = Field(..., description="Active development storage backend.")
    timestamp: datetime = Field(default_factory=utc_now, description="UTC time when the health response was emitted.")
    request_id: str | None = Field(default=None, description="Correlated transport request identifier.")
    dependencies: dict[str, str] = Field(
        default_factory=dict,
        description="High-level dependency statuses for local runtime components.",
    )


class VersionResponse(StrictModel):
    """Version metadata for the current backend runtime."""

    application_name: str = Field(..., description="Configured application name.")
    environment: EnvironmentName = Field(..., description="Configured runtime environment.")
    application_version: str = Field(default=APPLICATION_VERSION, description="Current backend application version.")
    api_version: str = Field(..., description="Current HTTP API version.")
    schema_version: str = Field(default=SCHEMA_VERSION_V1, description="Canonical schema family version.")


class DealIntakeRequest(StrictModel):
    """Typed request used by the deal intake endpoint."""

    deal_id: str | None = Field(default=None, description="Optional upstream deal identifier. Generated if omitted.")
    borrower_id: str = Field(..., description="Stable borrower identifier.")
    deal_name: str = Field(..., description="Human-readable deal name for analyst traceability.")
    source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Source documents supplied with the initial deal packet.",
    )
    submitted_by: str | None = Field(default=None, description="Optional actor or system that submitted the deal.")
    external_reference: str | None = Field(default=None, description="Optional external reference for reconciliation.")
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible extension bag for intake metadata.",
    )


class DealIntakeResponse(StrictModel):
    """Typed response returned by the deal intake endpoint."""

    deal_id: str = Field(..., description="Stable stored deal identifier.")
    borrower_id: str = Field(..., description="Stable borrower identifier.")
    deal_name: str = Field(..., description="Human-readable stored deal name.")
    status: DealLifecycleStatus = Field(..., description="Current persisted deal lifecycle status.")
    source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Stored source document references for the deal.",
    )
    received_at: datetime = Field(..., description="UTC timestamp when the deal was accepted.")


class UnderwritingRunRequest(StrictModel):
    """Typed request used to trigger a local agent-orchestrated underwriting run."""

    deal_id: str = Field(..., description="Previously ingested deal identifier.")
    requested_agents: list[str] = Field(
        default_factory=list,
        description="Optional override list of agents to include in the local workflow.",
    )
    requested_outputs: list[str] = Field(
        default_factory=lambda: ["credit_memo"],
        description="Optional override list of workflow outputs to produce.",
    )
    force_rerun: bool = Field(
        default=False,
        description="Whether to ignore existing development-time workflow artifacts and create a fresh run.",
    )


class UnderwritingRunResponse(StrictModel):
    """Typed response returned after the local underwriting flow completes."""

    workflow_id: str = Field(..., description="Generated underwriting workflow identifier.")
    deal_id: str = Field(..., description="Deal identifier associated with the workflow.")
    borrower_id: str = Field(..., description="Borrower identifier associated with the workflow.")
    status: WorkflowStatus = Field(..., description="Workflow execution status.")
    memo_id: str = Field(..., description="Generated memo identifier for retrieval.")
    orchestration: OrchestrationPayload = Field(..., description="Structured orchestration plan used for the run.")
    memo: CreditMemoPayload = Field(..., description="Structured citation-backed memo generated for analyst review.")
    critic_assessment: CriticAssessmentPayload | None = Field(
        default=None,
        description="Structured critic and QA findings generated during the run.",
    )
    placeholder_output: bool = Field(
        default=False,
        description="Explicit flag indicating that the runtime output is a placeholder or degraded artifact.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal runtime warnings that should be surfaced to operators.",
    )
    created_at: datetime = Field(..., description="UTC time when the workflow was created.")
    completed_at: datetime = Field(..., description="UTC time when the workflow completed.")


class MemoRetrievalResponse(StrictModel):
    """Typed response returned when a stored memo is retrieved."""

    memo_id: str = Field(..., description="Stored memo identifier.")
    workflow_id: str = Field(..., description="Associated underwriting workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    status: MemoStatus = Field(..., description="Persisted memo lifecycle status.")
    payload: CreditMemoPayload = Field(..., description="Structured stored memo payload.")
    critic_assessment: CriticAssessmentPayload | None = Field(
        default=None,
        description="Structured critic and QA findings associated with the memo workflow.",
    )
    analyst_actions: list["AnalystActionResponse"] = Field(
        default_factory=list,
        description="Persisted analyst actions recorded against the memo.",
    )
    placeholder_output: bool = Field(
        default=False,
        description="Explicit flag indicating that the memo payload is a placeholder or degraded artifact.",
    )
    created_at: datetime = Field(..., description="UTC time when the memo was created.")


class DocumentUploadResponse(StrictModel):
    """Typed response returned when a real document object is uploaded for a deal."""

    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    document_id: str = Field(..., description="Persisted normalized document identifier.")
    uploaded_object_id: str = Field(..., description="Persisted uploaded-object identifier.")
    normalized_source_document: SourceDocumentRef = Field(..., description="Normalized source-document reference.")


class AnalystActionRequest(StrictModel):
    """Typed request used to persist an analyst action."""

    decision: AnalystDecision = Field(..., description="Analyst decision for the subject.")
    subject_type: AnalystSubjectType = Field(..., description="Scope of the analyst action.")
    subject_id: str | None = Field(default=None, description="Subject identifier within the memo.")
    rationale: str | None = Field(default=None, description="Optional analyst rationale.")
    edited_payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional structured edit payload for edit actions.",
    )


class AnalystActionResponse(StrictModel):
    """Typed response returned for a persisted analyst action."""

    action_id: str = Field(..., description="Persisted analyst-action identifier.")
    memo_id: str = Field(..., description="Associated memo identifier.")
    workflow_id: str = Field(..., description="Associated workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    actor_id: str = Field(..., description="Authenticated actor identifier.")
    actor_name: str = Field(..., description="Authenticated actor display name.")
    actor_roles: list[ActorRole] = Field(default_factory=list, description="Roles granted to the actor.")
    decision: AnalystDecision = Field(..., description="Analyst decision taken for the subject.")
    subject_type: AnalystSubjectType = Field(..., description="Scope of the analyst action.")
    subject_id: str | None = Field(default=None, description="Subject identifier within the memo.")
    rationale: str | None = Field(default=None, description="Optional analyst rationale.")
    edited_payload: dict[str, Any] = Field(default_factory=dict, description="Optional structured edit payload.")
    created_at: datetime = Field(..., description="UTC action creation timestamp.")


MemoRetrievalResponse.model_rebuild()
