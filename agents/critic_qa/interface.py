"""Deterministic local implementation of the critic and QA agent."""

from __future__ import annotations

from dataclasses import dataclass

from agents.base.interface import BaseAgent
from agents.base.types import AgentName, ToolName
from agents.critic_qa.schemas import (
    CriticQAAgentRequest,
    CriticQAAgentResponse,
    CriticQAExecutionPlan,
    CriticQARawOutput,
)
from agents.tools.base.contracts import RetrievalToolInput
from agents.tools.retrieval_tool import RetrievalTool
from agents.tools.retrieval_tool.diagnostics import build_retrieval_diagnostic
from backend.common.enums import DocumentType
from backend.common.enums import RiskSeverity
from backend.schemas.critic import CriticAssessmentPayload, CriticIssue


@dataclass(slots=True)
class CriticQAAgent(
    BaseAgent[CriticQAAgentRequest, CriticQAExecutionPlan, CriticQARawOutput, CriticQAAgentResponse]
):
    """Validate completeness and simple consistency across specialist outputs."""

    retrieval_tool: RetrievalTool

    name = AgentName.CRITIC_QA
    version = "0.3.0"
    description = "Checks completeness, evidence coverage, and simple cross-artifact consistency."
    required_tools = (ToolName.RETRIEVAL,)

    def validate_input(self, input_data: CriticQAAgentRequest | dict[str, object]) -> CriticQAAgentRequest:
        return CriticQAAgentRequest.model_validate(input_data)

    def plan(self, validated_input: CriticQAAgentRequest) -> CriticQAExecutionPlan:
        return CriticQAExecutionPlan(
            artifact_ids=list(validated_input.artifact_ids),
            required_tools=[tool.value for tool in self.required_tools],
        )

    def run(self, validated_input: CriticQAAgentRequest, plan: CriticQAExecutionPlan) -> CriticQARawOutput:
        retrieval_output = self.retrieval_tool.execute(
            RetrievalToolInput(
                request_id=validated_input.request_id,
                query="underwriting output completeness consistency evidence",
                top_k=2,
            )
        )
        retrieval_diagnostics = [
            build_retrieval_diagnostic(
                agent_name=self.name.value,
                retrieval_output=retrieval_output,
            )
        ]
        citations = [result.citation_id for result in retrieval_output.results]
        issues: list[CriticIssue] = []
        inconsistencies: list[str] = []
        hallucination_flags: list[str] = []
        policy_violations: list[str] = []
        has_covenant_source_document = any(
            document.document_type in {DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE}
            for document in validated_input.source_documents
        )

        if validated_input.financial_metrics is None:
            issues.append(
                self._issue(
                    "missing_financial",
                    "completeness",
                    "Financial metrics output is missing.",
                    citations,
                    affected_fields=["financial_analysis_section"],
                )
            )
        if validated_input.covenant_compliance is None and has_covenant_source_document:
            issues.append(
                self._issue(
                    "missing_covenants",
                    "completeness",
                    "Covenant compliance output is missing despite covenant source documents being available.",
                    citations,
                    affected_fields=["covenant_section"],
                )
            )
        if validated_input.industry_risk is None:
            issues.append(
                self._issue(
                    "missing_industry",
                    "completeness",
                    "Industry risk output is missing.",
                    citations,
                    affected_fields=["industry_risk_section"],
                )
            )

        if validated_input.financial_metrics is not None:
            for trace in validated_input.financial_metrics.calculation_trace:
                if not trace.source_citations:
                    hallucination_flags.append(f"Financial metric '{trace.metric_name}' lacks source citations.")

        if validated_input.financial_metrics is not None and validated_input.covenant_compliance is not None:
            leverage = validated_input.financial_metrics.leverage_ratio.value
            covenant_map = {result.covenant_id: result for result in validated_input.covenant_compliance.covenant_results}
            leverage_result = covenant_map.get("max_leverage")
            dscr_result = covenant_map.get("min_dscr")
            if leverage_result is not None and leverage > 4.50 and leverage_result.breach_flag is False:
                inconsistencies.append("Financial leverage exceeds the local covenant threshold without a covenant breach.")
                issues.append(
                    self._issue(
                        "leverage_inconsistency",
                        "consistency",
                        "Leverage ratio is inconsistent with covenant breach evaluation.",
                        citations,
                        affected_fields=["financial_analysis_section", "covenant_section"],
                    )
                )
            if dscr_result is not None and validated_input.financial_metrics.dscr.value < 1.20 and dscr_result.breach_flag is False:
                inconsistencies.append("DSCR falls below threshold without a covenant breach flag.")
                issues.append(
                    self._issue(
                        "dscr_inconsistency",
                        "consistency",
                        "DSCR is inconsistent with covenant breach evaluation.",
                        citations,
                        affected_fields=["financial_analysis_section", "covenant_section"],
                    )
                )

        if validated_input.industry_risk is not None:
            for signal in validated_input.industry_risk.risk_signals:
                if not signal.citations:
                    hallucination_flags.append(f"Risk signal '{signal.signal_id}' lacks citations.")
            if not validated_input.industry_risk.relative_positioning:
                policy_violations.append("Industry risk output lacks relative positioning statements.")

        if validated_input.covenant_compliance is not None:
            if not validated_input.covenant_compliance.covenant_definitions:
                policy_violations.append("Covenant output lacks covenant definitions.")
            for definition in validated_input.covenant_compliance.covenant_definitions:
                if not definition.source_citations:
                    hallucination_flags.append(f"Covenant definition '{definition.covenant_id}' lacks source citations.")
            for result in validated_input.covenant_compliance.covenant_results:
                if not result.supporting_evidence:
                    hallucination_flags.append(f"Covenant result '{result.covenant_id}' lacks supporting evidence.")

        issue_count = len(issues) + len(hallucination_flags) + len(policy_violations)
        overall_confidence_adjustment = round(max(-0.4, -(issue_count * 0.08)), 4)
        payload = CriticAssessmentPayload(
            issues_detected=issues,
            inconsistencies=inconsistencies,
            hallucination_flags=hallucination_flags,
            policy_violations=policy_violations,
            overall_confidence_adjustment=overall_confidence_adjustment,
        )
        return CriticQARawOutput(
            payload=payload,
            retrieval_diagnostics=retrieval_diagnostics,
        )

    def postprocess(
        self,
        raw_output: CriticQARawOutput,
        validated_input: CriticQAAgentRequest,
    ) -> CriticQAAgentResponse:
        confidence_score = max(0.4, 0.86 + raw_output.payload.overall_confidence_adjustment)
        return CriticQAAgentResponse(
            request_id=validated_input.request_id,
            agent_name=self.name.value,
            source_documents=validated_input.source_documents,
            confidence_score=confidence_score,
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output.payload,
            warnings=raw_output.payload.inconsistencies,
            extensions={
                "retrieval_diagnostics": [item.model_dump(mode="json") for item in raw_output.retrieval_diagnostics]
            },
        )

    def validate_output(self, output_data: CriticQAAgentResponse | dict[str, object]) -> CriticQAAgentResponse:
        return CriticQAAgentResponse.model_validate(output_data)

    def _issue(
        self,
        issue_id: str,
        category: str,
        description: str,
        citations: list[str],
        *,
        affected_fields: list[str],
    ) -> CriticIssue:
        """Build a structured critic issue."""

        return CriticIssue(
            issue_id=issue_id,
            category=category,
            severity=RiskSeverity.MODERATE,
            description=description,
            affected_fields=affected_fields,
            citations=citations,
        )
