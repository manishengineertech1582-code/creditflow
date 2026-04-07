"""Typed persistence records for multi-tenant local, pilot, and production-boundary storage adapters."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import Field

from backend.common.enums import (
    ActorRole,
    AnalystDecision,
    AnalystSubjectType,
    DealLifecycleStatus,
    DocumentLifecycleStatus,
    DocumentType,
    MemoStatus,
    WorkflowStatus,
)
from backend.ingestion.models import ExtractedDocumentPage
from backend.common.tenancy import get_current_tenant_id
from backend.common.time import utc_now
from backend.schemas.common import SourceDocumentRef, StrictModel
from backend.schemas.memo import CreditMemoPayload
from backend.schemas.orchestration import OrchestrationPayload


class TenantScopedStorageRecord(StrictModel):
    """Base record persisted inside tenant-aware storage adapters."""

    tenant_id: str = Field(default_factory=get_current_tenant_id, description="Tenant identifier owning the record.")


class StoredArtifactCitation(TenantScopedStorageRecord):
    """Structured citation record persisted with documents, artifacts, and memos."""

    citation_id: str = Field(..., description="Stable citation identifier.")
    document_id: str = Field(..., description="Referenced document identifier.")
    document_type: DocumentType = Field(..., description="Normalized document type for the citation source.")
    file_name: str = Field(..., description="Source file name for analyst traceability.")
    section_id: str | None = Field(default=None, description="Referenced section identifier when available.")
    page_number: int | None = Field(default=None, ge=1, description="Primary page number for the citation.")
    excerpt: str = Field(..., description="Short evidence excerpt shown to downstream systems.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    filing_date: date | None = Field(default=None, description="Optional filing or effective date.")
    extraction_method: str | None = Field(default=None, description="Extraction method used for the cited evidence.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the cited evidence.")
    confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="Extraction confidence for the evidence.")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible citation metadata bag.")


class StoredDocumentSection(TenantScopedStorageRecord):
    """Normalized parsed section stored for a registered source document."""

    section_id: str = Field(..., description="Stable normalized section identifier.")
    title: str | None = Field(default=None, description="Optional normalized section title.")
    text: str = Field(..., description="Normalized section text used by parser and retrieval layers.")
    source_document: str | None = Field(default=None, description="Stable source document identifier backing the chunk.")
    page_number: int | None = Field(default=None, ge=1, description="Primary page number for the chunk.")
    document_type: DocumentType | None = Field(default=None, description="Document type carried forward for audit.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    page_refs: list[int] = Field(default_factory=list, description="Source page references associated with the section.")
    section_type: str = Field(..., description="Normalized section category used by downstream flows.")
    citation: StoredArtifactCitation = Field(..., description="Structured citation for the section.")
    source_file: str = Field(..., description="Original source file backing the section.")
    extraction_method: str = Field(..., description="Method that produced the section text.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the chunk text.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence for the section.")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible section metadata bag.")


class StoredUploadedObjectRecord(TenantScopedStorageRecord):
    """Durably persisted uploaded document object used by the ingestion boundary."""

    object_id: str = Field(..., description="Stable uploaded-object identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    document_id: str | None = Field(default=None, description="Linked document identifier once normalized.")
    file_name: str = Field(..., description="Original uploaded file name.")
    content_type: str | None = Field(default=None, description="Reported content type for the upload.")
    byte_size: int = Field(..., ge=0, description="Uploaded object size in bytes.")
    sha256_hex: str = Field(..., description="SHA-256 checksum for integrity and deduplication.")
    storage_uri: str = Field(..., description="Durable URI for the stored object.")
    storage_provider: str = Field(..., description="Named object-storage provider backing the upload.")
    object_key: str = Field(..., description="Provider-side object key or relative path.")
    uploaded_by: str | None = Field(default=None, description="Actor identifier that uploaded the file.")
    uploaded_at: datetime = Field(default_factory=utc_now, description="UTC upload timestamp.")
    extracted_text: str | None = Field(default=None, description="Text extracted from the uploaded object when available.")
    extracted_pages: list[ExtractedDocumentPage] = Field(
        default_factory=list,
        description="Structured extracted pages or sheets retained for downstream traceability.",
    )
    extraction_method: str | None = Field(default=None, description="Primary extraction method used for the upload.")
    ocr_used: bool = Field(default=False, description="Whether OCR was used while extracting the upload.")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible metadata bag for upload attributes.")


class StoredDocumentRecord(TenantScopedStorageRecord):
    """Persisted representation of a normalized source document."""

    document_id: str = Field(..., description="Stable document identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    status: DocumentLifecycleStatus = Field(..., description="Lifecycle status for the registered document.")
    document_type: DocumentType = Field(..., description="Normalized document type label.")
    document_version: str = Field(..., description="Version or fingerprint for the source document.")
    file_name: str = Field(..., description="Original or normalized file name.")
    parser_strategy: str = Field(..., description="Named parser strategy used during normalization.")
    uploaded_object_id: str | None = Field(default=None, description="Linked uploaded object identifier when present.")
    storage_uri: str | None = Field(default=None, description="Durable storage location for uploaded content when present.")
    content_type: str | None = Field(default=None, description="Uploaded content type when present.")
    company_name: str | None = Field(default=None, description="Optional company or issuer metadata.")
    filing_date: date | None = Field(default=None, description="Optional filing or effective date.")
    registered_at: datetime = Field(default_factory=utc_now, description="UTC registration timestamp.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC last-updated timestamp.")
    source_ref: SourceDocumentRef = Field(..., description="Canonical source-document reference for the document.")
    raw_text: str = Field(..., description="Normalized raw text used to derive sections.")
    sections: list[StoredDocumentSection] = Field(
        default_factory=list,
        description="Normalized sections available for parser and retrieval adapters.",
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible document metadata bag.")


class StoredDealRecord(TenantScopedStorageRecord):
    """Persisted representation of an ingested deal."""

    deal_id: str = Field(..., description="Stable deal identifier.")
    borrower_id: str = Field(..., description="Stable borrower identifier.")
    deal_name: str = Field(..., description="Human-readable deal name.")
    status: DealLifecycleStatus = Field(..., description="Lifecycle state for the ingested deal.")
    source_documents: list[SourceDocumentRef] = Field(default_factory=list, description="Source document references stored with the deal.")
    registered_document_ids: list[str] = Field(default_factory=list, description="Stored document identifiers registered during ingestion.")
    uploaded_object_ids: list[str] = Field(default_factory=list, description="Durably stored uploaded-object identifiers associated with the deal.")
    submitted_by: str | None = Field(default=None, description="Optional submitting actor identifier.")
    external_reference: str | None = Field(default=None, description="Optional external reconciliation identifier.")
    received_at: datetime = Field(default_factory=utc_now, description="UTC time when the deal was accepted.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC time when the deal was last updated.")
    extensions: dict[str, Any] = Field(default_factory=dict, description="Forward-compatible extension bag for intake metadata.")


class StoredWorkflowRecord(TenantScopedStorageRecord):
    """Persisted representation of an underwriting workflow."""

    workflow_id: str = Field(..., description="Stable workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    request_id: str = Field(..., description="Runtime request identifier for the workflow.")
    trace_id: str | None = Field(default=None, description="Trace identifier correlated to the transport request.")
    session_id: str | None = Field(default=None, description="Session identifier for the initiating actor when available.")
    initiated_by_actor_id: str | None = Field(default=None, description="Actor identifier that initiated the workflow.")
    idempotency_key: str = Field(..., description="Idempotency key used to deduplicate retries.")
    status: WorkflowStatus = Field(..., description="Lifecycle status for the workflow.")
    requested_agents: list[str] = Field(default_factory=list, description="Ordered agent names requested for the workflow.")
    requested_outputs: list[str] = Field(default_factory=list, description="Requested workflow outputs to produce.")
    source_document_ids: list[str] = Field(default_factory=list, description="Stored document identifiers available to the workflow.")
    extracted_output_ids: list[str] = Field(default_factory=list, description="Persisted extracted-output artifact identifiers produced by the workflow.")
    orchestration: OrchestrationPayload = Field(..., description="Structured orchestration plan for the workflow.")
    memo_id: str | None = Field(default=None, description="Associated memo identifier when available.")
    placeholder_execution: bool = Field(default=False, description="Explicit flag showing the workflow executed a non-production placeholder path.")
    warnings: list[str] = Field(default_factory=list, description="Non-fatal workflow warnings surfaced to operators.")
    created_at: datetime = Field(default_factory=utc_now, description="UTC time when the workflow was created.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC time when the workflow was last updated.")


class StoredExtractedOutputRecord(TenantScopedStorageRecord):
    """Persisted extracted output generated by a specialist or orchestration step."""

    artifact_id: str = Field(..., description="Stable artifact identifier.")
    workflow_id: str = Field(..., description="Associated workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    agent_name: str = Field(..., description="Agent responsible for the extracted artifact.")
    artifact_type: str = Field(..., description="Artifact type such as financial_metrics or critic_assessment.")
    payload: dict[str, Any] = Field(..., description="JSON-serializable artifact payload.")
    citations: list[StoredArtifactCitation] = Field(default_factory=list, description="Structured citations supporting the artifact output.")
    created_at: datetime = Field(default_factory=utc_now, description="UTC creation timestamp.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC last-updated timestamp.")


class StoredMemoRecord(TenantScopedStorageRecord):
    """Persisted representation of a credit memo artifact."""

    memo_id: str = Field(..., description="Stable memo identifier.")
    workflow_id: str = Field(..., description="Associated underwriting workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    borrower_id: str = Field(..., description="Associated borrower identifier.")
    source_document_ids: list[str] = Field(default_factory=list, description="Source documents referenced by the memo.")
    status: MemoStatus = Field(..., description="Persisted memo lifecycle status.")
    payload: CreditMemoPayload = Field(..., description="Structured memo payload.")
    placeholder_output: bool = Field(default=False, description="Explicit flag showing the memo content is a non-production placeholder.")
    created_at: datetime = Field(default_factory=utc_now, description="UTC time when the memo was created.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC time when the memo was last updated.")


class StoredAnalystActionRecord(TenantScopedStorageRecord):
    """Persisted analyst action tied to a memo, section, or critic finding."""

    action_id: str = Field(..., description="Stable analyst-action identifier.")
    memo_id: str = Field(..., description="Associated memo identifier.")
    workflow_id: str = Field(..., description="Associated workflow identifier.")
    deal_id: str = Field(..., description="Associated deal identifier.")
    actor_id: str = Field(..., description="Authenticated actor identifier.")
    actor_name: str = Field(..., description="Human-readable actor display name.")
    actor_roles: list[ActorRole] = Field(default_factory=list, description="Roles granted to the actor.")
    decision: AnalystDecision = Field(..., description="Analyst decision taken for the subject.")
    subject_type: AnalystSubjectType = Field(..., description="Scope of the analyst action.")
    subject_id: str | None = Field(default=None, description="Subject identifier within the memo or critic output.")
    rationale: str | None = Field(default=None, description="Optional analyst rationale or disposition notes.")
    edited_payload: dict[str, Any] = Field(default_factory=dict, description="Optional structured edit payload when the action is an edit.")
    created_at: datetime = Field(default_factory=utc_now, description="UTC action creation timestamp.")
    updated_at: datetime = Field(default_factory=utc_now, description="UTC action update timestamp.")
