"""Deterministic local implementation of the industry-risk agent."""

from __future__ import annotations

from dataclasses import dataclass
import re

from agents.base.errors import AgentExecutionError
from agents.base.interface import BaseAgent
from agents.base.types import AgentName, ToolName
from agents.industry_risk.schemas import (
    IndustryRiskAgentRequest,
    IndustryRiskAgentResponse,
    IndustryRiskExecutionPlan,
    IndustryRiskRawOutput,
)
from agents.tools.base.contracts import RetrievalToolInput
from agents.tools.financial_calculator_tool import FinancialCalculatorTool
from agents.tools.market_data_tool import MarketDataTool
from agents.tools.retrieval_tool import RetrievalTool
from agents.tools.retrieval_tool.diagnostics import build_retrieval_diagnostic
from backend.common.enums import RiskSeverity, RiskTrend
from backend.common.utils import deduplicate_preserve_order
from backend.schemas.industry_risk import BenchmarkMetric, IndustryRiskPayload, RiskSignal


@dataclass(slots=True)
class IndustryRiskAgent(
    BaseAgent[IndustryRiskAgentRequest, IndustryRiskExecutionPlan, IndustryRiskRawOutput, IndustryRiskAgentResponse]
):
    """Compare borrower metrics against deterministic local market benchmarks."""

    retrieval_tool: RetrievalTool
    market_data_tool: MarketDataTool
    financial_calculator_tool: FinancialCalculatorTool

    name = AgentName.INDUSTRY_RISK
    version = "0.3.0"
    description = "Builds deterministic industry positioning and risk signals from local tool outputs."
    required_tools = (ToolName.RETRIEVAL, ToolName.FINANCIAL_CALCULATOR)
    _SIGNAL_KEYWORDS = (
        "demand",
        "competition",
        "competitive",
        "margin",
        "pressure",
        "cost",
        "labor",
        "reimbursement",
        "regulation",
        "antitrust",
        "pricing",
        "inflation",
    )

    def validate_input(self, input_data: IndustryRiskAgentRequest | dict[str, object]) -> IndustryRiskAgentRequest:
        return IndustryRiskAgentRequest.model_validate(input_data)

    def plan(self, validated_input: IndustryRiskAgentRequest) -> IndustryRiskExecutionPlan:
        return IndustryRiskExecutionPlan(
            sector=validated_input.sector,
            required_tools=[tool.value for tool in self.required_tools],
        )

    def run(self, validated_input: IndustryRiskAgentRequest, plan: IndustryRiskExecutionPlan) -> IndustryRiskRawOutput:
        retrieval_output = self.retrieval_tool.execute(
            RetrievalToolInput(
                request_id=validated_input.request_id,
                query=f"{plan.sector} sector outlook competitive demand margin pressure",
                top_k=3,
            )
        )
        grounded_results = self._select_grounded_results(retrieval_output.results)
        if not grounded_results:
            raise AgentExecutionError(
                f"Industry risk analysis requires document-backed evidence for sector '{plan.sector}'. No retrieval hits were found."
            )
        retrieval_output = retrieval_output.model_copy(update={"results": grounded_results}, deep=True)
        retrieval_diagnostics = [
            build_retrieval_diagnostic(
                agent_name=self.name.value,
                retrieval_output=retrieval_output,
            )
        ]
        benchmark_metrics = self._build_grounded_positioning()
        risk_signals = self._build_risk_signals(retrieval_output)
        severity_score = round(
            min(
                1.0,
                sum(self._severity_to_score(signal.severity) for signal in risk_signals) / max(len(risk_signals), 1),
            ),
            4,
        )
        payload = IndustryRiskPayload(
            sector=validated_input.sector,
            benchmark_metrics=benchmark_metrics,
            relative_positioning=self._build_relative_positioning(validated_input.sector, retrieval_output.results),
            macro_factors=self._build_macro_factors(retrieval_output.results),
            risk_signals=risk_signals,
            severity_score=severity_score,
        )
        return IndustryRiskRawOutput(
            payload=payload,
            retrieval_diagnostics=retrieval_diagnostics,
        )

    def postprocess(
        self,
        raw_output: IndustryRiskRawOutput,
        validated_input: IndustryRiskAgentRequest,
    ) -> IndustryRiskAgentResponse:
        confidence_score = 0.79 if raw_output.payload.benchmark_metrics else 0.68
        return IndustryRiskAgentResponse(
            request_id=validated_input.request_id,
            agent_name=self.name.value,
            source_documents=validated_input.source_documents,
            confidence_score=confidence_score,
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output.payload,
            extensions={
                "retrieval_diagnostics": [item.model_dump(mode="json") for item in raw_output.retrieval_diagnostics]
            },
        )

    def validate_output(self, output_data: IndustryRiskAgentResponse | dict[str, object]) -> IndustryRiskAgentResponse:
        return IndustryRiskAgentResponse.model_validate(output_data)

    def _build_grounded_positioning(self) -> list[BenchmarkMetric]:
        """Return no benchmark metrics rather than fabricating a peer comparison."""

        return []

    def _build_risk_signals(self, retrieval_output) -> list[RiskSignal]:
        """Build grounded risk signals from retrieved document evidence."""

        signals: list[RiskSignal] = []
        seen_categories: set[str] = set()
        for index, result in enumerate(retrieval_output.results, start=1):
            snippet = self._normalize_snippet(result.snippet)
            lowered = snippet.lower()
            severity = RiskSeverity.MODERATE
            trend = RiskTrend.STABLE
            category = "sector"
            if any(keyword in lowered for keyword in ("inflation", "pressure", "cost", "labor shortage", "reimbursement")):
                category = "margin"
                severity = RiskSeverity.HIGH
                trend = RiskTrend.DETERIORATING
            elif any(keyword in lowered for keyword in ("demand", "growth", "volume")):
                category = "demand"
                severity = RiskSeverity.MODERATE
                trend = RiskTrend.STABLE
            elif any(keyword in lowered for keyword in ("competition", "competitive", "antitrust")):
                category = "competition"
                severity = RiskSeverity.MODERATE
                trend = RiskTrend.UNCERTAIN
            elif any(keyword in lowered for keyword in ("policy", "regulation", "regulatory")):
                category = "policy"
                severity = RiskSeverity.MODERATE
                trend = RiskTrend.UNCERTAIN
            if category in seen_categories:
                continue
            seen_categories.add(category)
            signals.append(
                RiskSignal(
                    signal_id=f"grounded_signal_{index}",
                    category=category,
                    severity=severity,
                    trend=trend,
                    rationale=snippet,
                    citations=[result.citation_id],
                )
            )
        return signals

    def _severity_to_score(self, severity: RiskSeverity) -> float:
        """Translate normalized severity into a score used for aggregation."""

        if severity == RiskSeverity.LOW:
            return 0.25
        if severity == RiskSeverity.MODERATE:
            return 0.55
        if severity == RiskSeverity.HIGH:
            return 0.8
        return 1.0

    def _select_grounded_results(self, results):
        ranked = sorted(
            results,
            key=lambda item: (self._keyword_hit_count(item.snippet), item.score),
            reverse=True,
        )
        deduplicated = []
        seen_snippets: set[str] = set()
        for result in ranked:
            normalized = self._normalize_snippet(result.snippet).lower()
            if not normalized or normalized in seen_snippets:
                continue
            seen_snippets.add(normalized)
            deduplicated.append(result)
        filtered = [result for result in deduplicated if self._keyword_hit_count(result.snippet) > 0]
        return (filtered or deduplicated)[:3]

    def _build_relative_positioning(self, sector: str, results) -> list[str]:
        statements = [
            f"{sector}: {self._normalize_snippet(result.snippet)}"
            for result in results
        ]
        return deduplicate_preserve_order(statements)[:3]

    def _build_macro_factors(self, results) -> list[str]:
        return deduplicate_preserve_order(
            [self._normalize_snippet(result.snippet) for result in results]
        )[:3]

    def _keyword_hit_count(self, snippet: str) -> int:
        lowered = snippet.lower()
        return sum(1 for keyword in self._SIGNAL_KEYWORDS if keyword in lowered)

    def _normalize_snippet(self, snippet: str) -> str:
        collapsed = re.sub(r"\s+", " ", snippet).strip()
        collapsed = re.sub(r"([,.;:)\]])([A-Za-z$])", r"\1 \2", collapsed)
        collapsed = re.sub(r"([a-z])([A-Z])", r"\1 \2", collapsed)
        if len(collapsed) > 220:
            return f"{collapsed[:217].rstrip()}..."
        return collapsed
