"""Deterministic local implementation of the orchestrator agent."""

from __future__ import annotations

from dataclasses import dataclass

from agents.base.interface import BaseAgent
from agents.base.types import AgentName
from agents.covenant_compliance.agent import CovenantComplianceAgent
from agents.covenant_compliance.schemas import CovenantComplianceAgentRequest
from agents.critic_qa.agent import CriticQAAgent
from agents.critic_qa.schemas import CriticQAAgentRequest
from agents.financial_analyst.agent import FinancialAnalystAgent
from agents.financial_analyst.schemas import FinancialAnalystAgentRequest
from agents.industry_risk.agent import IndustryRiskAgent
from agents.industry_risk.schemas import IndustryRiskAgentRequest
from agents.orchestrator.schemas import (
    OrchestratorAgentRequest,
    OrchestratorAgentResponse,
    OrchestratorExecutionPlan,
    OrchestratorPayload,
)
from backend.common.utils import deduplicate_preserve_order
from backend.schemas.common import ProcessingMetadata
from backend.schemas.memo import MemoRetrievalDiagnostic
from backend.schemas.orchestration import OrchestrationDependency, OrchestrationStep

_DEFAULT_AGENT_ORDER = [
    AgentName.FINANCIAL_ANALYST.value,
    AgentName.COVENANT_COMPLIANCE.value,
    AgentName.INDUSTRY_RISK.value,
    AgentName.CRITIC_QA.value,
]


@dataclass(slots=True)
class OrchestratorAgent(
    BaseAgent[OrchestratorAgentRequest, OrchestratorExecutionPlan, OrchestratorPayload, OrchestratorAgentResponse]
):
    """Coordinate deterministic local specialist agents and aggregate their outputs."""

    financial_analyst_agent: FinancialAnalystAgent
    covenant_compliance_agent: CovenantComplianceAgent
    industry_risk_agent: IndustryRiskAgent
    critic_qa_agent: CriticQAAgent

    name = AgentName.ORCHESTRATOR
    version = "0.3.0"
    description = "Plans and executes the local specialist-agent underwriting workflow."

    def validate_input(self, input_data: OrchestratorAgentRequest | dict[str, object]) -> OrchestratorAgentRequest:
        return OrchestratorAgentRequest.model_validate(input_data)

    def plan(self, validated_input: OrchestratorAgentRequest) -> OrchestratorExecutionPlan:
        resolved_agents = self._resolve_requested_agents(validated_input.requested_agents)
        artifact_lookup = {
            AgentName.FINANCIAL_ANALYST.value: "financial_metrics",
            AgentName.COVENANT_COMPLIANCE.value: "covenant_compliance",
            AgentName.INDUSTRY_RISK.value: "industry_risk",
            AgentName.CRITIC_QA.value: "critic_assessment",
        }
        steps: list[OrchestrationStep] = []
        for index, agent_name in enumerate(resolved_agents, start=1):
            dependencies: list[OrchestrationDependency] = []
            if agent_name in {AgentName.COVENANT_COMPLIANCE.value, AgentName.INDUSTRY_RISK.value}:
                dependencies.append(
                    OrchestrationDependency(
                        dependency_id=f"dep_{agent_name}_financial",
                        required_artifact="financial_metrics",
                        producer_agent=AgentName.FINANCIAL_ANALYST.value,
                    )
                )
            if agent_name == AgentName.CRITIC_QA.value:
                dependencies.extend(
                    [
                        OrchestrationDependency(
                            dependency_id=f"dep_critic_{artifact_lookup[dependency_agent]}",
                            required_artifact=artifact_lookup[dependency_agent],
                            producer_agent=dependency_agent,
                        )
                        for dependency_agent in resolved_agents
                        if dependency_agent != AgentName.CRITIC_QA.value
                    ]
                )

            steps.append(
                OrchestrationStep(
                    step_id=f"step_{index}",
                    sequence=index,
                    agent_name=agent_name,
                    objective=f"Execute {agent_name} for deal '{validated_input.deal_name}'.",
                    dependencies=dependencies,
                    required_tools=[tool.value for tool in self._agent_for_name(agent_name).declared_tool_dependencies()],
                    expected_output_artifacts=[artifact_lookup[agent_name]],
                )
            )

        return OrchestratorExecutionPlan(
            workflow_id=validated_input.processing_metadata.workflow_id or validated_input.request_id,
            steps=steps,
            requested_outputs=list(validated_input.requested_outputs or ["credit_memo"]),
            required_artifacts=deduplicate_preserve_order(
                [artifact for step in steps for artifact in step.expected_output_artifacts]
            ),
        )

    def run(self, validated_input: OrchestratorAgentRequest, plan: OrchestratorExecutionPlan) -> OrchestratorPayload:
        financial_response = None
        covenant_response = None
        industry_response = None
        critic_response = None
        agent_confidence_scores: dict[str, float] = {}
        retrieval_diagnostics: list[MemoRetrievalDiagnostic] = []

        for step in plan.steps:
            if step.agent_name == AgentName.FINANCIAL_ANALYST.value:
                financial_response = self._run_financial_agent(validated_input)
                agent_confidence_scores[step.agent_name] = financial_response.confidence_score
            elif step.agent_name == AgentName.COVENANT_COMPLIANCE.value:
                covenant_response = self._run_covenant_agent(validated_input, financial_response.payload if financial_response else None)
                agent_confidence_scores[step.agent_name] = covenant_response.confidence_score
                retrieval_diagnostics.extend(self._diagnostics_from_response(covenant_response))
            elif step.agent_name == AgentName.INDUSTRY_RISK.value:
                industry_response = self._run_industry_agent(validated_input, financial_response.payload if financial_response else None)
                agent_confidence_scores[step.agent_name] = industry_response.confidence_score
                retrieval_diagnostics.extend(self._diagnostics_from_response(industry_response))
            elif step.agent_name == AgentName.CRITIC_QA.value:
                critic_response = self._run_critic_agent(
                    validated_input,
                    financial_response.payload if financial_response else None,
                    covenant_response.payload if covenant_response else None,
                    industry_response.payload if industry_response else None,
                )
                agent_confidence_scores[step.agent_name] = critic_response.confidence_score
                retrieval_diagnostics.extend(self._diagnostics_from_response(critic_response))

        next_action = (
            "Route workflow to analyst review with critic findings."
            if critic_response and critic_response.payload.issues_detected
            else "Assemble memo from deterministic agent outputs and route to analyst review."
        )
        return OrchestratorPayload(
            workflow_id=plan.workflow_id,
            steps=plan.steps,
            required_artifacts=plan.required_artifacts,
            next_action=next_action,
            financial_metrics=financial_response.payload if financial_response else None,
            covenant_compliance=covenant_response.payload if covenant_response else None,
            industry_risk=industry_response.payload if industry_response else None,
            critic_assessment=critic_response.payload if critic_response else None,
            agent_execution_order=[step.agent_name for step in plan.steps],
            agent_confidence_scores=agent_confidence_scores,
            retrieval_diagnostics=retrieval_diagnostics,
        )

    def postprocess(
        self,
        raw_output: OrchestratorPayload,
        validated_input: OrchestratorAgentRequest,
    ) -> OrchestratorAgentResponse:
        critic_adjustment = raw_output.critic_assessment.overall_confidence_adjustment if raw_output.critic_assessment else 0.0
        specialist_confidences = list(raw_output.agent_confidence_scores.values())
        base_confidence = sum(specialist_confidences) / len(specialist_confidences) if specialist_confidences else 0.5
        warnings = list(raw_output.critic_assessment.inconsistencies) if raw_output.critic_assessment else []
        return OrchestratorAgentResponse(
            request_id=validated_input.request_id,
            agent_name=self.name.value,
            source_documents=validated_input.source_documents,
            confidence_score=max(0.0, min(1.0, round(base_confidence + critic_adjustment, 4))),
            processing_metadata=validated_input.processing_metadata,
            payload=raw_output,
            warnings=warnings,
            extensions={
                "retrieval_diagnostics": [item.model_dump(mode="json") for item in raw_output.retrieval_diagnostics]
            },
        )

    def validate_output(self, output_data: OrchestratorAgentResponse | dict[str, object]) -> OrchestratorAgentResponse:
        return OrchestratorAgentResponse.model_validate(output_data)

    def _resolve_requested_agents(self, requested_agents: list[str]) -> list[str]:
        """Normalize requested agents into a dependency-safe execution order."""

        normalized = [agent for agent in requested_agents if agent != self.name.value] if requested_agents else []
        resolved = normalized or list(_DEFAULT_AGENT_ORDER)
        if AgentName.COVENANT_COMPLIANCE.value in resolved and AgentName.FINANCIAL_ANALYST.value not in resolved:
            resolved.insert(0, AgentName.FINANCIAL_ANALYST.value)
        if AgentName.INDUSTRY_RISK.value in resolved and AgentName.FINANCIAL_ANALYST.value not in resolved:
            resolved.insert(0, AgentName.FINANCIAL_ANALYST.value)
        if AgentName.CRITIC_QA.value in resolved:
            resolved = [agent for agent in resolved if agent != AgentName.CRITIC_QA.value] + [AgentName.CRITIC_QA.value]
        return deduplicate_preserve_order(resolved)

    def _agent_for_name(self, agent_name: str):
        """Return the concrete specialist agent for a canonical name."""

        mapping = {
            AgentName.FINANCIAL_ANALYST.value: self.financial_analyst_agent,
            AgentName.COVENANT_COMPLIANCE.value: self.covenant_compliance_agent,
            AgentName.INDUSTRY_RISK.value: self.industry_risk_agent,
            AgentName.CRITIC_QA.value: self.critic_qa_agent,
        }
        return mapping[agent_name]

    def _child_processing_metadata(self, parent: OrchestratorAgentRequest, agent_name: str) -> ProcessingMetadata:
        """Create child processing metadata for a specialist agent execution."""

        child_request_id = f"{parent.request_id}_{agent_name}"
        return ProcessingMetadata(
            request_id=child_request_id,
            idempotency_key=f"{parent.processing_metadata.idempotency_key}:{agent_name}",
            workflow_id=parent.processing_metadata.workflow_id,
            trace_id=parent.processing_metadata.trace_id,
            attempt=parent.processing_metadata.attempt,
            max_attempts=parent.processing_metadata.max_attempts,
            tags=deduplicate_preserve_order([*parent.processing_metadata.tags, agent_name]),
        )

    def _diagnostics_from_response(self, response) -> list[MemoRetrievalDiagnostic]:
        payload = response.extensions.get("retrieval_diagnostics", [])
        diagnostics: list[MemoRetrievalDiagnostic] = []
        for item in payload:
            try:
                diagnostics.append(MemoRetrievalDiagnostic.model_validate(item))
            except Exception:
                continue
        return diagnostics

    def _run_financial_agent(self, validated_input: OrchestratorAgentRequest):
        """Execute the financial analyst agent and return its validated response."""

        request = FinancialAnalystAgentRequest(
            request_id=f"{validated_input.request_id}_{AgentName.FINANCIAL_ANALYST.value}",
            agent_name=AgentName.FINANCIAL_ANALYST.value,
            source_documents=validated_input.source_documents,
            processing_metadata=self._child_processing_metadata(validated_input, AgentName.FINANCIAL_ANALYST.value),
            borrower_id=validated_input.borrower_id,
            reporting_period=validated_input.reporting_period,
            currency=validated_input.currency,
        )
        validated_request = self.financial_analyst_agent.validate_input(request)
        plan = self.financial_analyst_agent.plan(validated_request)
        raw_output = self.financial_analyst_agent.run(validated_request, plan)
        return self.financial_analyst_agent.validate_output(
            self.financial_analyst_agent.postprocess(raw_output, validated_request)
        )

    def _run_covenant_agent(self, validated_input: OrchestratorAgentRequest, financial_metrics):
        """Execute the covenant compliance agent and return its validated response."""

        request = CovenantComplianceAgentRequest(
            request_id=f"{validated_input.request_id}_{AgentName.COVENANT_COMPLIANCE.value}",
            agent_name=AgentName.COVENANT_COMPLIANCE.value,
            source_documents=validated_input.source_documents,
            processing_metadata=self._child_processing_metadata(validated_input, AgentName.COVENANT_COMPLIANCE.value),
            borrower_id=validated_input.borrower_id,
            agreement_id=validated_input.agreement_id,
            measurement_date=validated_input.measurement_date,
            financial_metrics=financial_metrics,
        )
        validated_request = self.covenant_compliance_agent.validate_input(request)
        plan = self.covenant_compliance_agent.plan(validated_request)
        raw_output = self.covenant_compliance_agent.run(validated_request, plan)
        return self.covenant_compliance_agent.validate_output(
            self.covenant_compliance_agent.postprocess(raw_output, validated_request)
        )

    def _run_industry_agent(self, validated_input: OrchestratorAgentRequest, financial_metrics):
        """Execute the industry-risk agent and return its validated response."""

        request = IndustryRiskAgentRequest(
            request_id=f"{validated_input.request_id}_{AgentName.INDUSTRY_RISK.value}",
            agent_name=AgentName.INDUSTRY_RISK.value,
            source_documents=validated_input.source_documents,
            processing_metadata=self._child_processing_metadata(validated_input, AgentName.INDUSTRY_RISK.value),
            borrower_id=validated_input.borrower_id,
            sector=validated_input.sector,
            geography=validated_input.geography,
            benchmark_universe_id=None,
            financial_metrics=financial_metrics,
        )
        validated_request = self.industry_risk_agent.validate_input(request)
        plan = self.industry_risk_agent.plan(validated_request)
        raw_output = self.industry_risk_agent.run(validated_request, plan)
        return self.industry_risk_agent.validate_output(
            self.industry_risk_agent.postprocess(raw_output, validated_request)
        )

    def _run_critic_agent(self, validated_input: OrchestratorAgentRequest, financial_metrics, covenant_compliance, industry_risk):
        """Execute the critic agent and return its validated response."""

        request = CriticQAAgentRequest(
            request_id=f"{validated_input.request_id}_{AgentName.CRITIC_QA.value}",
            agent_name=AgentName.CRITIC_QA.value,
            source_documents=validated_input.source_documents,
            processing_metadata=self._child_processing_metadata(validated_input, AgentName.CRITIC_QA.value),
            workflow_id=validated_input.processing_metadata.workflow_id or validated_input.request_id,
            artifact_ids=["financial_metrics", "covenant_compliance", "industry_risk"],
            financial_metrics=financial_metrics,
            covenant_compliance=covenant_compliance,
            industry_risk=industry_risk,
        )
        validated_request = self.critic_qa_agent.validate_input(request)
        plan = self.critic_qa_agent.plan(validated_request)
        raw_output = self.critic_qa_agent.run(validated_request, plan)
        return self.critic_qa_agent.validate_output(self.critic_qa_agent.postprocess(raw_output, validated_request))
