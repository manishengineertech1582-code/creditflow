"""Industry and market risk assessment contracts."""

from __future__ import annotations

from pydantic import Field

from backend.common.enums import RiskSeverity, RiskTrend
from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, StrictModel


class BenchmarkMetric(StrictModel):
    """Benchmark metric used to compare the borrower against peers or sector norms."""

    name: str = Field(..., description="Benchmark metric name.")
    borrower_value: float = Field(..., description="Borrower value for the benchmark metric.")
    benchmark_value: float = Field(..., description="Reference benchmark value.")
    unit: str = Field(..., description="Unit of measure for both values.")
    relative_positioning: str = Field(..., description="Normalized statement of relative positioning.")


class RiskSignal(StrictModel):
    """Structured risk signal derived from external evidence or market data."""

    signal_id: str = Field(..., description="Stable identifier for the risk signal.")
    category: str = Field(..., description="Signal category such as demand, margin, policy, or competition.")
    severity: RiskSeverity = Field(..., description="Normalized risk severity.")
    trend: RiskTrend = Field(..., description="Normalized risk trend.")
    rationale: str = Field(..., description="Structured rationale for the signal.")
    citations: list[str] = Field(default_factory=list, description="Supporting citation identifiers.")


class IndustryRiskPayload(StrictModel):
    """Payload summarizing the borrower's relative industry and market position."""

    sector: str = Field(..., description="Primary sector or industry label.")
    benchmark_metrics: list[BenchmarkMetric] = Field(
        default_factory=list,
        description="Benchmark metrics used to position the borrower against its peer set.",
    )
    relative_positioning: list[str] = Field(
        default_factory=list,
        description="Structured statements describing borrower positioning versus benchmarks.",
    )
    macro_factors: list[str] = Field(
        default_factory=list,
        description="Macro or sector factors likely to affect borrower performance.",
    )
    risk_signals: list[RiskSignal] = Field(
        default_factory=list,
        description="Structured risk signals affecting the credit view.",
    )
    severity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized severity score across identified industry and market risks.",
    )


class IndustryRiskRequest(BaseAgentRequest):
    """Request contract for industry and market risk analysis."""

    borrower_id: str = Field(..., description="Stable borrower identifier.")
    sector: str = Field(..., description="Borrower sector or industry name.")
    geography: str | None = Field(default=None, description="Primary geography for risk context.")
    benchmark_universe_id: str | None = Field(default=None, description="Optional benchmark universe identifier.")


class IndustryRiskResponse(BaseAgentResponse):
    """Response contract for structured industry risk outputs."""

    payload: IndustryRiskPayload = Field(..., description="Industry risk payload.")
