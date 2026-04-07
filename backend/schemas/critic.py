"""Critic and QA assessment contracts."""

from __future__ import annotations

from pydantic import Field

from backend.common.enums import RiskSeverity
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, StrictModel


class CriticIssue(StrictModel):
    """Individual issue detected during QA review."""

    issue_id: str = Field(..., description="Stable identifier for the critic issue.")
    category: str = Field(..., description="Issue category such as inconsistency, hallucination, or policy violation.")
    severity: RiskSeverity = Field(..., description="Severity of the issue.")
    description: str = Field(..., description="Human-readable description of the issue.")
    affected_fields: list[str] = Field(
        default_factory=list,
        description="Structured list of affected fields or sections.",
    )
    citations: list[str] = Field(default_factory=list, description="Supporting citation identifiers for the issue.")


class CriticAssessmentPayload(StrictModel):
    """Payload summarizing QA findings across upstream agent outputs."""

    issues_detected: list[CriticIssue] = Field(
        default_factory=list,
        description="All detected issues found during QA review.",
    )
    inconsistencies: list[str] = Field(
        default_factory=list,
        description="Structured statements of cross-output inconsistencies.",
    )
    hallucination_flags: list[str] = Field(
        default_factory=list,
        description="Potential unsupported-claim flags requiring review.",
    )
    policy_violations: list[str] = Field(
        default_factory=list,
        description="Potential policy or governance violations detected in the outputs.",
    )
    overall_confidence_adjustment: float = Field(
        ...,
        ge=-1.0,
        le=1.0,
        description="Signed adjustment applied to upstream confidence based on critic findings.",
    )


class CriticAssessmentRequest(BaseAgentRequest):
    """Request contract for critic and QA validation."""

    workflow_id: str = Field(..., description="Workflow identifier for the set of outputs under review.")
    artifact_ids: list[str] = Field(
        default_factory=list,
        description="Identifiers for artifacts or outputs subject to QA review.",
    )


class CriticAssessmentResponse(BaseAgentResponse):
    """Response contract for critic and QA assessment."""

    payload: CriticAssessmentPayload = Field(..., description="Critic assessment payload.")
