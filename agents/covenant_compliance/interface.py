"""Deterministic local implementation of the covenant compliance agent."""

from __future__ import annotations

from dataclasses import dataclass

from agents.base.errors import AgentExecutionError
from agents.base.interface import BaseAgent
from agents.base.types import AgentName, ToolName
from agents.covenant_compliance.schemas import (
    CovenantComplianceAgentRequest,
    CovenantComplianceAgentResponse,
    CovenantComplianceExecutionPlan,
    CovenantComplianceRawOutput,
)
from agents.tools.base.contracts import DocumentParserToolInput, FinancialCalculatorToolInput, RetrievalToolInput
from agents.tools.document_parser_tool import DocumentParserTool
from agents.tools.financial_calculator_tool import FinancialCalculatorTool
from agents.tools.retrieval_tool import RetrievalTool
from agents.tools.retrieval_tool.diagnostics import build_retrieval_diagnostic
from backend.common.document_grounding import GroundedNumericEvidence, find_numeric_evidence
from backend.common.enums import CovenantStatus, DocumentType
from backend.schemas.common import CalculationInput, CalculationTrace
from backend.schemas.covenant import CovenantCheckResult, CovenantCompliancePayload, CovenantDefinition


@dataclass(slots=True)
class CovenantComplianceAgent(
    BaseAgent[
        CovenantComplianceAgentRequest,
        CovenantComplianceExecutionPlan,
        CovenantComplianceRawOutput,
        CovenantComplianceAgentResponse,
    ]
):
    """Extract covenant thresholds and test them against current financial metrics."""

    document_parser_tool: DocumentParserTool
    retrieval_tool: RetrievalTool
    financial_calculator_tool: FinancialCalculatorTool

    name = AgentName.COVENANT_COMPLIANCE
    version = "0.3.0"
    description = "Parses covenant definitions and performs deterministic compliance checks."
    required_tools = (ToolName.DOCUMENT_PARSER, ToolName.RETRIEVAL, ToolName.FINANCIAL_CALCULATOR)

    def validate_input(
        self,
        input_data: CovenantComplianceAgentRequest | dict[str, object],
    ) -> CovenantComplianceAgentRequest:
        return CovenantComplianceAgentRequest.model_validate(input_data)

    def plan(self, validated_input: CovenantComplianceAgentRequest) -> CovenantComplianceExecutionPlan:
        return CovenantComplianceExecutionPlan(
            agreement_scope=validated_input.agreement_id,
            required_tools=[tool.value for tool in self.required_tools],
        )

    def run(
        self,
        validated_input: CovenantComplianceAgentRequest,
        plan: CovenantComplianceExecutionPlan,
    ) -> CovenantComplianceRawOutput:
        target_documents = (
            [plan.agreement_scope]
            if plan.agreement_scope is not None
            else [
                document.document_id
                for document in validated_input.source_documents
                if document.document_type in {DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE}
            ]
        )
        if not target_documents:
            raise AgentExecutionError(
                "Covenant compliance requires a credit agreement or compliance certificate. "
                "Underwriting stopped because no covenant source document is in scope."
            )
        if validated_input.financial_metrics is None:
            raise AgentExecutionError(
                "Covenant compliance requires grounded financial metrics and will not default to NOT_TESTABLE."
            )

        parsed_sections = []
        for document_id in target_documents:
            parsed_document = self.document_parser_tool.execute(
                DocumentParserToolInput(
                    request_id=validated_input.request_id,
                    document_id=document_id,
                    parser_strategy="deterministic_v1",
                )
            )
            parsed_sections.extend(parsed_document.sections)

        max_leverage_evidence = find_numeric_evidence(parsed_sections, "max_leverage")
        min_dscr_evidence = find_numeric_evidence(parsed_sections, "min_dscr")
        if max_leverage_evidence is None or min_dscr_evidence is None:
            missing = [
                metric_name
                for metric_name, evidence in (
                    ("max_leverage", max_leverage_evidence),
                    ("min_dscr", min_dscr_evidence),
                )
                if evidence is None
            ]
            raise AgentExecutionError(
                "Covenant source documents did not contain grounded threshold evidence for "
                f"{missing}. Underwriting stopped instead of defaulting covenant thresholds."
            )

        retrieval_output = self.retrieval_tool.execute(
            RetrievalToolInput(
                request_id=validated_input.request_id,
                query="covenant leverage dscr compliance",
                top_k=3,
                document_filters=target_documents,
                document_type_filters=[DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE],
            )
        )
        if not retrieval_output.results:
            raise AgentExecutionError(
                "Covenant compliance retrieval returned zero evidence hits. Underwriting stopped instead of "
                "assembling a covenant claim without live retrieval support."
            )
        retrieval_diagnostics = [
            build_retrieval_diagnostic(
                agent_name=self.name.value,
                retrieval_output=retrieval_output,
            )
        ]
        supporting_evidence = list(
            dict.fromkeys(
                [
                    result.citation_id
                    for result in retrieval_output.results
                ]
                + [
                    max_leverage_evidence.citation_id,
                    min_dscr_evidence.citation_id,
                ]
            )
        )
        definitions = [
            CovenantDefinition(
                covenant_id="max_leverage",
                covenant_type="MAX_LEVERAGE",
                threshold_definition=f"Total debt / EBITDA must remain <= {max_leverage_evidence.value:.2f}x.",
                measurement_period="quarterly",
                source_citations=[max_leverage_evidence.citation_id],
            ),
            CovenantDefinition(
                covenant_id="min_dscr",
                covenant_type="MIN_DSCR",
                threshold_definition=f"DSCR must remain >= {min_dscr_evidence.value:.2f}x.",
                measurement_period="quarterly",
                source_citations=[min_dscr_evidence.citation_id],
            ),
        ]

        results = [
            self._build_max_leverage_result(validated_input, max_leverage_evidence, supporting_evidence),
            self._build_min_dscr_result(validated_input, min_dscr_evidence, supporting_evidence),
        ]
        payload = CovenantCompliancePayload(
            covenant_definitions=definitions,
            covenant_results=results,
            portfolio_summary=[
                f"{result.covenant_id} => {result.status.value} (headroom={result.headroom_pct:.2f}% if available)."
                if result.headroom_pct is not None
                else f"{result.covenant_id} => {result.status.value}."
                for result in results
            ],
        )
        return CovenantComplianceRawOutput(
            payload=payload,
            retrieval_diagnostics=retrieval_diagnostics,
        )

    def postprocess(
        self,
        raw_output: CovenantComplianceRawOutput,
        validated_input: CovenantComplianceAgentRequest,
    ) -> CovenantComplianceAgentResponse:
        confidence_score = 0.86
        warnings: list[str] = []
        return CovenantComplianceAgentResponse(
            request_id=validated_input.request_id,
            agent_name=self.name.value,
            source_documents=validated_input.source_documents,
            confidence_score=confidence_score,
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output.payload,
            warnings=warnings,
            extensions={
                "retrieval_diagnostics": [item.model_dump(mode="json") for item in raw_output.retrieval_diagnostics]
            },
        )

    def validate_output(
        self,
        output_data: CovenantComplianceAgentResponse | dict[str, object],
    ) -> CovenantComplianceAgentResponse:
        return CovenantComplianceAgentResponse.model_validate(output_data)

    def _build_max_leverage_result(
        self,
        validated_input: CovenantComplianceAgentRequest,
        threshold_evidence: GroundedNumericEvidence,
        supporting_evidence: list[str],
    ) -> CovenantCheckResult:
        """Evaluate the maximum leverage covenant."""

        current_value = validated_input.financial_metrics.leverage_ratio.value
        headroom_output = self.financial_calculator_tool.execute(
            FinancialCalculatorToolInput(
                request_id=validated_input.request_id,
                formula_name="headroom_pct_upper",
                inputs={"threshold": threshold_evidence.value, "current_value": current_value},
                units={"threshold": "x", "current_value": "x"},
            )
        )
        trace = CalculationTrace(
            trace_id=headroom_output.trace_id,
            metric_name="max_leverage_headroom_pct",
            formula_name="headroom_pct_upper",
            inputs=[
                CalculationInput(
                    name="threshold",
                    value=threshold_evidence.value,
                    unit="x",
                    source_document_id=self._document_id_from_citation(threshold_evidence.citation_id),
                    source_section_id=threshold_evidence.section_id,
                ),
                CalculationInput(name="current_value", value=current_value, unit="x"),
            ],
            output_value=headroom_output.output_value,
            unit=headroom_output.unit,
            source_citations=list(dict.fromkeys([threshold_evidence.citation_id, *supporting_evidence])),
        )
        breach_flag = current_value > threshold_evidence.value
        status = CovenantStatus.BREACH if breach_flag else (
            CovenantStatus.WARNING if headroom_output.output_value < 15.0 else CovenantStatus.COMPLIANT
        )
        return CovenantCheckResult(
            covenant_id="max_leverage",
            current_value=current_value,
            threshold_definition=f"<= {threshold_evidence.value:.2f}x",
            headroom_pct=headroom_output.output_value,
            breach_flag=breach_flag,
            status=status,
            supporting_evidence=list(dict.fromkeys([threshold_evidence.citation_id, *supporting_evidence])),
            calculation_traces=[trace],
        )

    def _build_min_dscr_result(
        self,
        validated_input: CovenantComplianceAgentRequest,
        threshold_evidence: GroundedNumericEvidence,
        supporting_evidence: list[str],
    ) -> CovenantCheckResult:
        """Evaluate the minimum DSCR covenant."""

        current_value = validated_input.financial_metrics.dscr.value
        headroom_output = self.financial_calculator_tool.execute(
            FinancialCalculatorToolInput(
                request_id=validated_input.request_id,
                formula_name="headroom_pct_lower",
                inputs={"threshold": threshold_evidence.value, "current_value": current_value},
                units={"threshold": "x", "current_value": "x"},
            )
        )
        trace = CalculationTrace(
            trace_id=headroom_output.trace_id,
            metric_name="min_dscr_headroom_pct",
            formula_name="headroom_pct_lower",
            inputs=[
                CalculationInput(
                    name="threshold",
                    value=threshold_evidence.value,
                    unit="x",
                    source_document_id=self._document_id_from_citation(threshold_evidence.citation_id),
                    source_section_id=threshold_evidence.section_id,
                ),
                CalculationInput(name="current_value", value=current_value, unit="x"),
            ],
            output_value=headroom_output.output_value,
            unit=headroom_output.unit,
            source_citations=list(dict.fromkeys([threshold_evidence.citation_id, *supporting_evidence])),
        )
        breach_flag = current_value < threshold_evidence.value
        status = CovenantStatus.BREACH if breach_flag else (
            CovenantStatus.WARNING if headroom_output.output_value < 15.0 else CovenantStatus.COMPLIANT
        )
        return CovenantCheckResult(
            covenant_id="min_dscr",
            current_value=current_value,
            threshold_definition=f">= {threshold_evidence.value:.2f}x",
            headroom_pct=headroom_output.output_value,
            breach_flag=breach_flag,
            status=status,
            supporting_evidence=list(dict.fromkeys([threshold_evidence.citation_id, *supporting_evidence])),
            calculation_traces=[trace],
        )

    def _document_id_from_citation(self, citation_id: str) -> str | None:
        parts = citation_id.split("::")
        if len(parts) >= 2:
            return parts[1]
        return None
