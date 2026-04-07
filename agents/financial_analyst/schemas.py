"""Typed bindings for the financial analyst agent."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.financial import FinancialMetricsPayload, FinancialMetricsRequest, FinancialMetricsResponse
from backend.schemas.common import StrictModel


class FinancialAnalystExecutionPlan(StrictModel):
    """Execution plan for financial analysis."""

    requested_metrics: list[str] = Field(default_factory=list, description="Metrics to compute or validate.")
    document_ids: list[str] = Field(default_factory=list, description="Source documents selected for parsing.")
    required_tools: list[str] = Field(default_factory=list, description="Tools needed for execution.")


class FinancialAnalystAgentRequest(FinancialMetricsRequest):
    """Financial analyst request binding."""


class FinancialAnalystAgentResponse(FinancialMetricsResponse):
    """Financial analyst response binding."""


class FinancialAnalystRawOutput(StrictModel):
    """Raw structured output placeholder before final response normalization."""

    payload: FinancialMetricsPayload = Field(..., description="Financial metrics payload.")
