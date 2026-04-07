"""Typed bindings for the critic and QA agent."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.covenant import CovenantCompliancePayload
from backend.schemas.common import StrictModel
from backend.schemas.critic import CriticAssessmentPayload, CriticAssessmentRequest, CriticAssessmentResponse
from backend.schemas.financial import FinancialMetricsPayload
from backend.schemas.industry_risk import IndustryRiskPayload
from backend.schemas.memo import MemoRetrievalDiagnostic


class CriticQAExecutionPlan(StrictModel):
    """Execution plan for QA review."""

    artifact_ids: list[str] = Field(default_factory=list, description="Artifacts selected for review.")
    required_tools: list[str] = Field(default_factory=list, description="Tools needed for execution.")


class CriticQAAgentRequest(CriticAssessmentRequest):
    """Critic QA request binding."""

    financial_metrics: FinancialMetricsPayload | None = Field(
        default=None,
        description="Financial metrics output available for completeness and consistency checks.",
    )
    covenant_compliance: CovenantCompliancePayload | None = Field(
        default=None,
        description="Covenant compliance output available for consistency checks.",
    )
    industry_risk: IndustryRiskPayload | None = Field(
        default=None,
        description="Industry risk output available for completeness and evidence checks.",
    )


class CriticQAAgentResponse(CriticAssessmentResponse):
    """Critic QA response binding."""


class CriticQARawOutput(StrictModel):
    """Raw structured output placeholder before response normalization."""

    payload: CriticAssessmentPayload = Field(..., description="Critic assessment payload.")
    retrieval_diagnostics: list[MemoRetrievalDiagnostic] = Field(
        default_factory=list,
        description="Retrieval diagnostics captured during QA evidence lookup.",
    )
