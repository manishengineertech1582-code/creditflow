"""Covenant extraction and compliance contracts."""

from __future__ import annotations

from pydantic import Field

from backend.common.enums import CovenantStatus
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, CalculationTrace, StrictModel


class CovenantDefinition(StrictModel):
    """Normalized covenant definition extracted from source material."""

    covenant_id: str = Field(..., description="Stable covenant identifier.")
    covenant_type: str = Field(..., description="Normalized covenant type label.")
    threshold_definition: str = Field(..., description="Threshold language or normalized threshold definition.")
    measurement_period: str = Field(..., description="Measurement period used for covenant testing.")
    source_citations: list[str] = Field(
        default_factory=list,
        description="Citation identifiers supporting the extracted covenant definition.",
    )


class CovenantCheckResult(StrictModel):
    """Result of testing a covenant against current borrower performance."""

    covenant_id: str = Field(..., description="Stable covenant identifier.")
    current_value: float | None = Field(
        default=None,
        description="Current measured value for the covenant formula where testable.",
    )
    threshold_definition: str = Field(..., description="Threshold used for the compliance check.")
    headroom_pct: float | None = Field(
        default=None,
        description="Headroom percentage relative to the covenant threshold where meaningful.",
    )
    breach_flag: bool = Field(..., description="Whether the covenant is currently in breach.")
    status: CovenantStatus = Field(..., description="Normalized covenant compliance state.")
    supporting_evidence: list[str] = Field(
        default_factory=list,
        description="Evidence or citation identifiers supporting the result.",
    )
    calculation_traces: list[CalculationTrace] = Field(
        default_factory=list,
        description="Deterministic calculation traces supporting current value and headroom calculations.",
    )


class CovenantCompliancePayload(StrictModel):
    """Payload containing extracted covenant definitions and compliance outcomes."""

    covenant_definitions: list[CovenantDefinition] = Field(
        default_factory=list,
        description="Normalized covenant definitions in scope for the borrower.",
    )
    covenant_results: list[CovenantCheckResult] = Field(
        default_factory=list,
        description="Compliance results for each tested covenant.",
    )
    portfolio_summary: list[str] = Field(
        default_factory=list,
        description="High-level structured summary items for downstream memo assembly.",
    )


class CovenantComplianceRequest(BaseAgentRequest):
    """Request contract for covenant extraction and compliance testing."""

    borrower_id: str = Field(..., description="Stable borrower identifier.")
    agreement_id: str | None = Field(default=None, description="Optional agreement identifier.")
    measurement_date: str = Field(..., description="As-of date or measurement period identifier.")


class CovenantComplianceResponse(BaseAgentResponse):
    """Response contract for covenant compliance outputs."""

    payload: CovenantCompliancePayload = Field(..., description="Covenant compliance payload.")
