"""Deterministic local implementation of the financial analyst agent."""

from __future__ import annotations

from dataclasses import dataclass

from agents.base.errors import AgentExecutionError
from agents.base.interface import BaseAgent
from agents.base.types import AgentName, ToolName
from agents.financial_analyst.schemas import (
    FinancialAnalystAgentRequest,
    FinancialAnalystAgentResponse,
    FinancialAnalystExecutionPlan,
    FinancialAnalystRawOutput,
)
from agents.tools.base.contracts import DocumentParserToolInput, FinancialCalculatorToolInput
from agents.tools.document_parser_tool import DocumentParserTool
from agents.tools.financial_calculator_tool import FinancialCalculatorTool
from backend.common.document_grounding import GroundedNumericEvidence, find_numeric_evidence
from backend.schemas.common import CalculationInput, CalculationTrace
from backend.schemas.financial import FinancialMetricValue, FinancialMetricsPayload


@dataclass(slots=True)
class FinancialAnalystAgent(
    BaseAgent[
        FinancialAnalystAgentRequest,
        FinancialAnalystExecutionPlan,
        FinancialAnalystRawOutput,
        FinancialAnalystAgentResponse,
    ]
):
    """Generate deterministic financial metrics from parsed document sections."""

    document_parser_tool: DocumentParserTool
    financial_calculator_tool: FinancialCalculatorTool

    name = AgentName.FINANCIAL_ANALYST
    version = "0.3.0"
    description = "Calculates financial metrics from deterministic parsed-document inputs."
    required_tools = (ToolName.DOCUMENT_PARSER, ToolName.FINANCIAL_CALCULATOR)

    def validate_input(self, input_data: FinancialAnalystAgentRequest | dict[str, object]) -> FinancialAnalystAgentRequest:
        return FinancialAnalystAgentRequest.model_validate(input_data)

    def plan(self, validated_input: FinancialAnalystAgentRequest) -> FinancialAnalystExecutionPlan:
        return FinancialAnalystExecutionPlan(
            requested_metrics=list(validated_input.requested_metrics),
            document_ids=[document.document_id for document in validated_input.source_documents],
            required_tools=[tool.value for tool in self.required_tools],
        )

    def run(
        self,
        validated_input: FinancialAnalystAgentRequest,
        plan: FinancialAnalystExecutionPlan,
    ) -> FinancialAnalystRawOutput:
        parsed_sections = []
        for document_id in plan.document_ids:
            parsed_document = self.document_parser_tool.execute(
                DocumentParserToolInput(
                    request_id=validated_input.request_id,
                    document_id=document_id,
                    parser_strategy="deterministic_v1",
                )
            )
            parsed_sections.extend(parsed_document.sections)

        evidences = {
            metric_name: find_numeric_evidence(parsed_sections, metric_name)
            for metric_name in ("revenue", "ebitda", "total_debt", "interest_expense", "scheduled_principal", "liquidity")
        }
        missing = sorted(metric_name for metric_name, evidence in evidences.items() if evidence is None)
        if missing:
            raise AgentExecutionError(
                "Financial analyst inputs are incomplete because the uploaded documents do not contain grounded evidence "
                f"for {missing}. Underwriting stopped instead of fabricating unsupported values."
            )

        reporting_date = validated_input.timestamp.date()
        revenue_evidence = self._require_evidence(evidences["revenue"], "revenue")
        ebitda_evidence = self._require_evidence(evidences["ebitda"], "ebitda")
        debt_evidence = self._require_evidence(evidences["total_debt"], "total_debt")
        interest_evidence = self._require_evidence(evidences["interest_expense"], "interest_expense")
        principal_evidence = self._require_evidence(evidences["scheduled_principal"], "scheduled_principal")
        liquidity_evidence = self._require_evidence(evidences["liquidity"], "liquidity")
        revenue = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="revenue",
            formula_name="identity",
            inputs={"revenue": revenue_evidence.value},
            units={"revenue": "USDm"},
            source_citations=[revenue_evidence.citation_id],
            as_of_date=reporting_date,
            currency=validated_input.currency,
            input_evidence=[("revenue", revenue_evidence, "USDm")],
        )
        ebitda = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="ebitda",
            formula_name="identity",
            inputs={"ebitda": ebitda_evidence.value},
            units={"ebitda": "USDm"},
            source_citations=[ebitda_evidence.citation_id],
            as_of_date=reporting_date,
            currency=validated_input.currency,
            input_evidence=[("ebitda", ebitda_evidence, "USDm")],
        )
        total_debt = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="total_debt",
            formula_name="identity",
            inputs={"total_debt": debt_evidence.value},
            units={"total_debt": "USDm"},
            source_citations=[debt_evidence.citation_id],
            as_of_date=reporting_date,
            currency=validated_input.currency,
            input_evidence=[("total_debt", debt_evidence, "USDm")],
        )
        leverage_ratio = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="leverage_ratio",
            formula_name="leverage_ratio",
            inputs={"total_debt": debt_evidence.value, "ebitda": ebitda_evidence.value},
            units={"total_debt": "USDm", "ebitda": "USDm"},
            source_citations=[debt_evidence.citation_id, ebitda_evidence.citation_id],
            as_of_date=reporting_date,
            currency=None,
            input_evidence=[
                ("total_debt", debt_evidence, "USDm"),
                ("ebitda", ebitda_evidence, "USDm"),
            ],
        )
        dscr = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="dscr",
            formula_name="dscr",
            inputs={
                "ebitda": ebitda_evidence.value,
                "interest_expense": interest_evidence.value,
                "scheduled_principal": principal_evidence.value,
            },
            units={"ebitda": "USDm", "interest_expense": "USDm", "scheduled_principal": "USDm"},
            source_citations=[
                ebitda_evidence.citation_id,
                interest_evidence.citation_id,
                principal_evidence.citation_id,
            ],
            as_of_date=reporting_date,
            currency=None,
            input_evidence=[
                ("ebitda", ebitda_evidence, "USDm"),
                ("interest_expense", interest_evidence, "USDm"),
                ("scheduled_principal", principal_evidence, "USDm"),
            ],
        )
        liquidity = self._build_metric(
            request_id=validated_input.request_id,
            metric_name="liquidity",
            formula_name="identity",
            inputs={"liquidity": liquidity_evidence.value},
            units={"liquidity": "USDm"},
            source_citations=[liquidity_evidence.citation_id],
            as_of_date=reporting_date,
            currency=validated_input.currency,
            input_evidence=[("liquidity", liquidity_evidence, "USDm")],
        )

        payload = FinancialMetricsPayload(
            reporting_period=validated_input.reporting_period,
            revenue=revenue,
            ebitda=ebitda,
            total_debt=total_debt,
            leverage_ratio=leverage_ratio,
            dscr=dscr,
            liquidity=liquidity,
            calculation_trace=[
                revenue.calculation_trace,
                ebitda.calculation_trace,
                total_debt.calculation_trace,
                leverage_ratio.calculation_trace,
                dscr.calculation_trace,
                liquidity.calculation_trace,
            ],
            data_quality_flags=[],
        )
        return FinancialAnalystRawOutput(payload=payload)

    def postprocess(
        self,
        raw_output: FinancialAnalystRawOutput,
        validated_input: FinancialAnalystAgentRequest,
    ) -> FinancialAnalystAgentResponse:
        confidence_score = 0.84 if not raw_output.payload.data_quality_flags else 0.72
        return FinancialAnalystAgentResponse(
            request_id=validated_input.request_id,
            agent_name=self.name.value,
            source_documents=validated_input.source_documents,
            confidence_score=confidence_score,
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output.payload,
            warnings=raw_output.payload.data_quality_flags,
        )

    def validate_output(
        self,
        output_data: FinancialAnalystAgentResponse | dict[str, object],
    ) -> FinancialAnalystAgentResponse:
        return FinancialAnalystAgentResponse.model_validate(output_data)

    def _build_metric(
        self,
        *,
        request_id: str,
        metric_name: str,
        formula_name: str,
        inputs: dict[str, float],
        units: dict[str, str],
        source_citations: list[str],
        as_of_date,
        currency: str | None,
        input_evidence: list[tuple[str, GroundedNumericEvidence, str]],
    ) -> FinancialMetricValue:
        """Build a typed financial metric and its calculation trace."""

        calculator_output = self.financial_calculator_tool.execute(
            FinancialCalculatorToolInput(
                request_id=request_id,
                formula_name=formula_name,
                inputs=inputs,
                units=units,
            )
        )
        trace = CalculationTrace(
            trace_id=calculator_output.trace_id,
            metric_name=metric_name,
            formula_name=formula_name,
            inputs=[
                CalculationInput(
                    name=input_name,
                    value=evidence.value,
                    unit=unit,
                    source_document_id=self._document_id_from_citation(evidence.citation_id),
                    source_section_id=evidence.section_id,
                )
                for input_name, evidence, unit in input_evidence
            ],
            output_value=calculator_output.output_value,
            unit=calculator_output.unit,
            as_of_date=as_of_date,
            source_citations=list(dict.fromkeys(source_citations)),
        )
        return FinancialMetricValue(
            value=calculator_output.output_value,
            unit=calculator_output.unit,
            currency=currency,
            as_of_date=as_of_date,
            calculation_trace=trace,
        )

    def _require_evidence(
        self,
        evidence: GroundedNumericEvidence | None,
        metric_name: str,
    ) -> GroundedNumericEvidence:
        if evidence is None:
            raise AgentExecutionError(f"Grounded evidence for '{metric_name}' is missing.")
        return evidence

    def _document_id_from_citation(self, citation_id: str) -> str | None:
        parts = citation_id.split("::")
        if len(parts) >= 2:
            return parts[1]
        return None
