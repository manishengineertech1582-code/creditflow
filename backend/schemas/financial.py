"""Financial analysis contracts for deterministic metric extraction and reporting."""

from __future__ import annotations

from datetime import date

from pydantic import Field

from backend.common.constants import DEFAULT_CURRENCY
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, CalculationTrace, StrictModel


class FinancialMetricValue(StrictModel):
    """Typed representation of a single financial metric."""

    value: float = Field(..., description="Numeric value for the metric.")
    unit: str = Field(..., description="Unit of measure for the metric.")
    currency: str | None = Field(default=DEFAULT_CURRENCY, description="Currency code where applicable.")
    as_of_date: date | None = Field(default=None, description="Effective date for the metric value.")
    calculation_trace: CalculationTrace = Field(
        ...,
        description="Deterministic trace proving how the metric value was derived.",
    )


class FinancialMetricsPayload(StrictModel):
    """Normalized payload containing the core financial metrics used in underwriting."""

    reporting_period: str = Field(..., description="Human-readable reporting period label.")
    revenue: FinancialMetricValue = Field(..., description="Revenue metric.")
    ebitda: FinancialMetricValue = Field(..., description="EBITDA metric.")
    total_debt: FinancialMetricValue = Field(..., description="Total debt metric.")
    leverage_ratio: FinancialMetricValue = Field(..., description="Leverage ratio metric.")
    dscr: FinancialMetricValue = Field(..., description="Debt service coverage ratio metric.")
    liquidity: FinancialMetricValue = Field(..., description="Liquidity metric.")
    calculation_trace: list[CalculationTrace] = Field(
        default_factory=list,
        description="Aggregate calculation traces for the payload, including derived supporting metrics.",
    )
    data_quality_flags: list[str] = Field(
        default_factory=list,
        description="Structured data quality or missing-data indicators.",
    )


class FinancialMetricsRequest(BaseAgentRequest):
    """Request contract for financial metric extraction and calculation."""

    borrower_id: str = Field(..., description="Stable borrower identifier.")
    reporting_period: str = Field(..., description="Reporting period to evaluate.")
    currency: str = Field(default=DEFAULT_CURRENCY, description="Expected presentation currency.")
    requested_metrics: list[str] = Field(
        default_factory=lambda: ["revenue", "ebitda", "total_debt", "leverage_ratio", "dscr", "liquidity"],
        description="Requested financial metrics to compute or validate.",
    )


class FinancialMetricsResponse(BaseAgentResponse):
    """Response contract for structured financial metrics."""

    payload: FinancialMetricsPayload = Field(..., description="Financial metrics payload.")
