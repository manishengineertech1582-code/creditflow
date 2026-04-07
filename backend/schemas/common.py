"""Common Pydantic models shared by all agent and tool contracts."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.common.constants import DEFAULT_CONFIDENCE_SCORE, DEFAULT_MAX_RETRY_ATTEMPTS, SCHEMA_VERSION_V1
from backend.common.enums import DocumentType
from backend.common.time import utc_now
from backend.common.utils import compact_list


class StrictModel(BaseModel):
    """Base model with strict validation defaults for production contracts."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        use_enum_values=False,
        str_strip_whitespace=True,
    )


class SourceDocumentRef(StrictModel):
    """Reference to a source document used during analysis or generation."""

    document_id: str = Field(..., description="Stable internal identifier for the source document.")
    document_type: DocumentType = Field(..., description="Normalized document type label.")
    document_version: str = Field(..., description="Version or fingerprint for the source document.")
    file_name: str = Field(..., description="Original or normalized file name for analyst traceability.")
    section_refs: list[str] = Field(
        default_factory=list,
        description="Section identifiers within the document used by the current contract.",
    )
    page_refs: list[int] = Field(
        default_factory=list,
        description="Page numbers referenced by the current contract where available.",
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible extension bag for non-breaking contract evolution.",
    )


class CalculationInput(StrictModel):
    """Individual input element used in a deterministic financial calculation."""

    name: str = Field(..., description="Machine-readable input name.")
    value: float = Field(..., description="Numeric input value used by the calculation.")
    unit: str = Field(..., description="Unit of measure for the input value.")
    source_document_id: str | None = Field(
        default=None,
        description="Optional source document identifier for lineage back to document evidence.",
    )
    source_section_id: str | None = Field(
        default=None,
        description="Optional section identifier for lineage within a source document.",
    )
    as_of_date: date | None = Field(
        default=None,
        description="Business effective date for the input value.",
    )


class CalculationTrace(StrictModel):
    """Trace object proving how a numeric result was derived."""

    trace_id: str = Field(..., description="Stable identifier for the calculation trace.")
    metric_name: str = Field(..., description="Name of the resulting metric.")
    formula_name: str = Field(..., description="Human-readable formula label.")
    inputs: list[CalculationInput] = Field(
        default_factory=list,
        description="Ordered calculation inputs used to derive the output.",
    )
    adjustments: list[str] = Field(
        default_factory=list,
        description="Normalized explanations for any add-backs, exclusions, or adjustments.",
    )
    output_value: float = Field(..., description="Final numeric result produced by the calculation.")
    unit: str = Field(..., description="Unit of measure for the output.")
    as_of_date: date | None = Field(default=None, description="Business effective date for the output.")
    source_citations: list[str] = Field(
        default_factory=list,
        description="Citation identifiers supporting the calculation inputs and output.",
    )


class ProcessingMetadata(StrictModel):
    """Operational metadata for validation, retries, and observability."""

    request_id: str = Field(..., description="End-to-end request identifier.")
    idempotency_key: str = Field(..., description="Key used to make retries safe and deduplicable.")
    workflow_id: str | None = Field(default=None, description="Optional workflow identifier.")
    trace_id: str | None = Field(default=None, description="Optional distributed trace identifier.")
    attempt: int = Field(default=1, ge=1, description="Current execution attempt number.")
    max_attempts: int = Field(
        default=DEFAULT_MAX_RETRY_ATTEMPTS,
        ge=1,
        description="Maximum attempts allowed before a request is treated as terminally failed.",
    )
    tags: list[str] = Field(default_factory=list, description="Operational tags for logs and metrics.")
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible metadata bag for orchestration and observability extensions.",
    )


class BaseAgentRequest(StrictModel):
    """Base request contract for all agents and contract-aware services."""

    schema_version: str = Field(default=SCHEMA_VERSION_V1, description="Schema version for this request.")
    request_id: str = Field(..., description="Unique request identifier for the current contract.")
    agent_name: str = Field(..., description="Name of the agent expected to process this request.")
    timestamp: datetime = Field(default_factory=utc_now, description="UTC timestamp when the request was created.")
    source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Source documents available to the agent for evidence-backed processing.",
    )
    confidence_score: float = Field(
        default=DEFAULT_CONFIDENCE_SCORE,
        ge=0.0,
        le=1.0,
        description="Confidence assigned at request creation time, typically from upstream orchestration.",
    )
    processing_metadata: ProcessingMetadata = Field(
        ...,
        description="Operational metadata used for idempotency, retries, and tracing.",
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible extension bag for downstream schema evolution.",
    )


class BaseAgentResponse(StrictModel):
    """Base response contract returned by all agents."""

    schema_version: str = Field(default=SCHEMA_VERSION_V1, description="Schema version for this response.")
    request_id: str = Field(..., description="Request identifier echoed from the originating request.")
    agent_name: str = Field(..., description="Name of the agent that produced the response.")
    timestamp: datetime = Field(default_factory=utc_now, description="UTC timestamp when the response was created.")
    source_documents: list[SourceDocumentRef] = Field(
        default_factory=list,
        description="Source documents materially used in producing the response.",
    )
    confidence_score: float = Field(
        default=DEFAULT_CONFIDENCE_SCORE,
        ge=0.0,
        le=1.0,
        description="Overall confidence for the structured response payload.",
    )
    processing_metadata: ProcessingMetadata = Field(
        ...,
        description="Operational metadata associated with response generation and retry handling.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal warnings that downstream systems should surface or inspect.",
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible extension bag for response evolution.",
    )

    @field_validator("warnings")
    @classmethod
    def validate_warnings(cls, values: list[str]) -> list[str]:
        """Reject empty warning items to preserve clean downstream rendering."""

        return compact_list(values)
