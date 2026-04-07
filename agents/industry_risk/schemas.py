"""Typed bindings for the industry risk agent."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.common import StrictModel
from backend.schemas.financial import FinancialMetricsPayload
from backend.schemas.industry_risk import IndustryRiskPayload, IndustryRiskRequest, IndustryRiskResponse
from backend.schemas.memo import MemoRetrievalDiagnostic


class IndustryRiskExecutionPlan(StrictModel):
    """Execution plan for industry and market risk analysis."""

    sector: str = Field(..., description="Sector chosen for analysis.")
    required_tools: list[str] = Field(default_factory=list, description="Tools needed for execution.")


class IndustryRiskAgentRequest(IndustryRiskRequest):
    """Industry risk request binding."""

    financial_metrics: FinancialMetricsPayload | None = Field(
        default=None,
        description="Financial metrics available for benchmark comparison.",
    )


class IndustryRiskAgentResponse(IndustryRiskResponse):
    """Industry risk response binding."""


class IndustryRiskRawOutput(StrictModel):
    """Raw structured output placeholder before response normalization."""

    payload: IndustryRiskPayload = Field(..., description="Industry risk payload.")
    retrieval_diagnostics: list[MemoRetrievalDiagnostic] = Field(
        default_factory=list,
        description="Retrieval diagnostics captured during industry evidence lookup.",
    )
