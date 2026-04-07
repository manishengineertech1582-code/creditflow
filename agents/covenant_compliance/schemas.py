"""Typed bindings for the covenant compliance agent."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.memo import MemoRetrievalDiagnostic
from backend.schemas.financial import FinancialMetricsPayload
from backend.schemas.common import StrictModel
from backend.schemas.covenant import CovenantCompliancePayload, CovenantComplianceRequest, CovenantComplianceResponse


class CovenantComplianceExecutionPlan(StrictModel):
    """Execution plan for covenant extraction and testing."""

    agreement_scope: str | None = Field(default=None, description="Agreement scope selected for analysis.")
    required_tools: list[str] = Field(default_factory=list, description="Tools needed for execution.")


class CovenantComplianceAgentRequest(CovenantComplianceRequest):
    """Covenant compliance request binding."""

    financial_metrics: FinancialMetricsPayload | None = Field(
        default=None,
        description="Financial metrics available to support covenant testing.",
    )


class CovenantComplianceAgentResponse(CovenantComplianceResponse):
    """Covenant compliance response binding."""


class CovenantComplianceRawOutput(StrictModel):
    """Raw structured output placeholder before response normalization."""

    payload: CovenantCompliancePayload = Field(..., description="Covenant compliance payload.")
    retrieval_diagnostics: list[MemoRetrievalDiagnostic] = Field(
        default_factory=list,
        description="Retrieval diagnostics captured during covenant evidence lookup.",
    )
