"""Service that wires ingested documents and retrieval into the local agent graph."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import Field

from agents.base.types import AgentName
from agents.covenant_compliance import CovenantComplianceAgent
from agents.critic_qa import CriticQAAgent
from agents.financial_analyst import FinancialAnalystAgent
from agents.industry_risk import IndustryRiskAgent
from agents.orchestrator import OrchestratorAgent, OrchestratorAgentRequest, OrchestratorAgentResponse
from agents.tools import DocumentParserTool, FinancialCalculatorTool, MarketDataTool, RetrievalTool
from backend.common.enums import DocumentType
from backend.common.exceptions import ContractValidationError
from backend.common.logging import get_logger, log_event
from backend.common.utils import deduplicate_preserve_order
from backend.config import ApplicationConfig
from backend.retrieval import RetrievalService
from backend.schemas.common import ProcessingMetadata, StrictModel
from backend.storage.document_repository import DocumentRepository
from backend.storage.models import StoredDealRecord, StoredExtractedOutputRecord
from backend.common.ids import new_prefixed_id

_DEFAULT_SPECIALIST_ORDER = [
    AgentName.FINANCIAL_ANALYST.value,
    AgentName.COVENANT_COMPLIANCE.value,
    AgentName.INDUSTRY_RISK.value,
    AgentName.CRITIC_QA.value,
]

logger = get_logger(__name__)


class AgentOrchestrationExecution(StrictModel):
    """Structured result of a local orchestration run."""

    response: OrchestratorAgentResponse = Field(..., description="Validated orchestrator response.")
    extracted_outputs: list[StoredExtractedOutputRecord] = Field(
        default_factory=list,
        description="Extracted output artifacts derived from specialist payloads.",
    )


class ResolvedRequestedAgents(StrictModel):
    """Normalized agent selection plus explicit workflow warnings."""

    resolved_agents: list[str] = Field(default_factory=list, description="Agents that will execute for this workflow.")
    warnings: list[str] = Field(default_factory=list, description="Explicit non-fatal warnings about skipped default agents.")


@dataclass(slots=True)
class AgentOrchestrationService:
    """Construct local tool adapters and run the deterministic agent graph."""

    config: ApplicationConfig
    document_repository: DocumentRepository
    retrieval_service: RetrievalService

    def execute_underwriting_agents(
        self,
        *,
        deal: StoredDealRecord,
        workflow_id: str,
        request_id: str,
        trace_id: str | None = None,
        idempotency_key: str,
        requested_agents: list[str] | None = None,
        requested_outputs: list[str] | None = None,
    ) -> AgentOrchestrationExecution:
        """Run the orchestrator agent and return aggregated specialist outputs."""

        document_parser_tool = DocumentParserTool(document_repository=self.document_repository)
        registered_documents = self.document_repository.list_for_deal(deal.deal_id)
        retrieval_tool = RetrievalTool(
            retrieval_service=self.retrieval_service,
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            default_top_k=self.config.retrieval.default_top_k,
        )
        financial_calculator_tool = FinancialCalculatorTool()
        market_data_tool = MarketDataTool()

        financial_agent = FinancialAnalystAgent(
            document_parser_tool=document_parser_tool,
            financial_calculator_tool=financial_calculator_tool,
        )
        covenant_agent = CovenantComplianceAgent(
            document_parser_tool=document_parser_tool,
            retrieval_tool=retrieval_tool,
            financial_calculator_tool=financial_calculator_tool,
        )
        industry_agent = IndustryRiskAgent(
            retrieval_tool=retrieval_tool,
            market_data_tool=market_data_tool,
            financial_calculator_tool=financial_calculator_tool,
        )
        critic_agent = CriticQAAgent(retrieval_tool=retrieval_tool)
        orchestrator = OrchestratorAgent(
            financial_analyst_agent=financial_agent,
            covenant_compliance_agent=covenant_agent,
            industry_risk_agent=industry_agent,
            critic_qa_agent=critic_agent,
        )
        available_document_types = sorted({document.document_type.value for document in deal.source_documents})
        agent_resolution = self._resolve_requested_agents(requested_agents=requested_agents, deal=deal)
        resolved_requested_agents = agent_resolution.resolved_agents
        log_event(
            logger,
            logging.INFO,
            "agent_orchestration_agents_resolved",
            workflow_id=workflow_id,
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            requested_agents=requested_agents or [],
            resolved_agents=resolved_requested_agents,
            warnings=agent_resolution.warnings,
            available_document_types=available_document_types,
        )
        log_event(
            logger,
            logging.INFO,
            "agent_orchestration_started",
            workflow_id=workflow_id,
            deal_id=deal.deal_id,
            trace_id=trace_id,
            requested_agents=resolved_requested_agents,
            warnings=agent_resolution.warnings,
        )

        orchestrator_request = OrchestratorAgentRequest(
            request_id=request_id,
            agent_name=AgentName.ORCHESTRATOR.value,
            source_documents=deal.source_documents,
            processing_metadata=ProcessingMetadata(
                request_id=request_id,
                idempotency_key=idempotency_key,
                workflow_id=workflow_id,
                trace_id=trace_id or f"trace_{workflow_id}",
                tags=["phase6", "agent_orchestration", "document_backed", "observability_enabled"],
            ),
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            requested_agents=resolved_requested_agents,
            requested_outputs=list(requested_outputs or ["credit_memo"]),
            existing_artifact_ids=[],
            deal_name=deal.deal_name,
            reporting_period=self._required_extension(deal, "reporting_period"),
            measurement_date=self._required_extension(deal, "measurement_date"),
            sector=self._required_extension(deal, "sector"),
            geography=self._required_extension(deal, "geography"),
            agreement_id=self._agreement_id(deal),
            currency=self._required_extension(deal, "currency"),
        )
        try:
            validated_request = orchestrator.validate_input(orchestrator_request)
            plan = orchestrator.plan(validated_request)
            raw_output = orchestrator.run(validated_request, plan)
            response = orchestrator.validate_output(orchestrator.postprocess(raw_output, validated_request))
        except Exception as exc:
            log_event(
                logger,
                logging.ERROR,
                "agent_orchestration_failed",
                workflow_id=workflow_id,
                deal_id=deal.deal_id,
                borrower_id=deal.borrower_id,
                function_name="AgentOrchestrationService.execute_underwriting_agents",
                exception_type=exc.__class__.__name__,
                exception_message=str(exc),
                requested_agents=resolved_requested_agents,
                source_document_ids=[document.document_id for document in registered_documents],
                source_document_types=[document.document_type.value for document in registered_documents],
                file_paths=[document.storage_uri or document.file_name for document in registered_documents],
            )
            raise
        if agent_resolution.warnings:
            response = response.model_copy(
                update={
                    "warnings": deduplicate_preserve_order([*response.warnings, *agent_resolution.warnings]),
                },
                deep=True,
            )
        extracted_outputs = self._build_extracted_outputs(deal=deal, workflow_id=workflow_id, response=response)
        log_event(
            logger,
            logging.INFO,
            "agent_orchestration_completed",
            workflow_id=workflow_id,
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            artifact_count=len(extracted_outputs),
            warning_count=len(response.warnings),
        )
        return AgentOrchestrationExecution(
            response=response,
            extracted_outputs=extracted_outputs,
        )

    def _build_extracted_outputs(
        self,
        *,
        deal: StoredDealRecord,
        workflow_id: str,
        response: OrchestratorAgentResponse,
    ) -> list[StoredExtractedOutputRecord]:
        """Derive extracted output artifacts from the orchestrator payload."""

        payload = response.payload
        artifact_specs = [
            (AgentName.FINANCIAL_ANALYST.value, "financial_metrics", payload.financial_metrics, self._financial_citation_ids(payload)),
            (AgentName.COVENANT_COMPLIANCE.value, "covenant_compliance", payload.covenant_compliance, self._covenant_citation_ids(payload)),
            (AgentName.INDUSTRY_RISK.value, "industry_risk", payload.industry_risk, self._industry_citation_ids(payload)),
            (AgentName.CRITIC_QA.value, "critic_assessment", payload.critic_assessment, self._critic_citation_ids(payload)),
        ]
        artifacts: list[StoredExtractedOutputRecord] = []
        for agent_name, artifact_type, artifact_payload, citation_ids in artifact_specs:
            if artifact_payload is None:
                continue
            citations = [
                citation
                for citation_id in citation_ids
                if (citation := self.document_repository.resolve_citation(citation_id)) is not None
            ]
            artifacts.append(
                StoredExtractedOutputRecord(
                    artifact_id=new_prefixed_id("artifact"),
                    workflow_id=workflow_id,
                    deal_id=deal.deal_id,
                    borrower_id=deal.borrower_id,
                    agent_name=agent_name,
                    artifact_type=artifact_type,
                    payload=artifact_payload.model_dump(mode="json"),
                    citations=citations,
                )
            )
        return artifacts

    def _resolve_requested_agents(
        self,
        *,
        requested_agents: list[str] | None,
        deal: StoredDealRecord,
    ) -> ResolvedRequestedAgents:
        """Normalize requested agents for the orchestrator request."""

        configured_defaults = [agent for agent in self.config.agents.required if agent != AgentName.ORCHESTRATOR.value]
        available_document_types = {document.document_type for document in deal.source_documents}
        if requested_agents:
            resolved_agents = [agent for agent in requested_agents if agent != AgentName.ORCHESTRATOR.value]
            if (
                AgentName.COVENANT_COMPLIANCE.value in resolved_agents
                and not self._has_covenant_source_document(available_document_types)
            ):
                raise ContractValidationError(
                    "Requested agent 'covenant_compliance' requires a registered credit agreement or compliance certificate. "
                    "Upload a covenant source document before running covenant analysis."
                )
            return ResolvedRequestedAgents(
                resolved_agents=resolved_agents,
                warnings=[],
            )

        resolved_agents: list[str] = []
        warnings: list[str] = []
        for agent_name in configured_defaults or list(_DEFAULT_SPECIALIST_ORDER):
            if agent_name == AgentName.COVENANT_COMPLIANCE.value and not self._has_covenant_source_document(
                available_document_types
            ):
                warnings.append(
                    "Skipped covenant_compliance because no credit agreement or compliance certificate is registered for this deal."
                )
                continue
            resolved_agents.append(agent_name)
        return ResolvedRequestedAgents(resolved_agents=resolved_agents, warnings=warnings)

    def _has_covenant_source_document(self, document_types: set[DocumentType]) -> bool:
        """Return whether the deal has at least one covenant-eligible source document."""

        return bool(document_types & {DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE})

    def _agreement_id(self, deal: StoredDealRecord) -> str | None:
        """Return the most appropriate agreement identifier from source documents."""

        for document in deal.source_documents:
            if document.document_type in {DocumentType.CREDIT_AGREEMENT, DocumentType.COMPLIANCE_CERTIFICATE}:
                return document.document_id
        return None

    def _required_extension(self, deal: StoredDealRecord, key: str) -> str:
        """Return a required string extension or fail loudly."""

        value = deal.extensions.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        raise ContractValidationError(
            f"Deal '{deal.deal_id}' is missing required underwriting metadata '{key}'. "
            "Provide explicit deal extensions instead of relying on runtime defaults."
        )

    def _financial_citation_ids(self, payload) -> list[str]:
        if payload.financial_metrics is None:
            return []
        citations = []
        for trace in payload.financial_metrics.calculation_trace:
            citations.extend(trace.source_citations)
        return list(dict.fromkeys(citations))

    def _covenant_citation_ids(self, payload) -> list[str]:
        if payload.covenant_compliance is None:
            return []
        citations: list[str] = []
        for definition in payload.covenant_compliance.covenant_definitions:
            citations.extend(definition.source_citations)
        for result in payload.covenant_compliance.covenant_results:
            citations.extend(result.supporting_evidence)
            for trace in result.calculation_traces:
                citations.extend(trace.source_citations)
        return list(dict.fromkeys(citations))

    def _industry_citation_ids(self, payload) -> list[str]:
        if payload.industry_risk is None:
            return []
        citations: list[str] = []
        for signal in payload.industry_risk.risk_signals:
            citations.extend(signal.citations)
        return list(dict.fromkeys(citations))

    def _critic_citation_ids(self, payload) -> list[str]:
        if payload.critic_assessment is None:
            return []
        citations: list[str] = []
        for issue in payload.critic_assessment.issues_detected:
            citations.extend(issue.citations)
        return list(dict.fromkeys(citations))
