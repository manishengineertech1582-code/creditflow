"""Service layer for executing the local agent-orchestrated underwriting flow."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import Field

from backend.common.exceptions import ContractValidationError, ExtractionError, NotFoundError
from backend.common.logging import get_logger, log_event
from backend.common.trace import trace_scope
from backend.common.utils import deduplicate_preserve_order
from backend.schemas.common import StrictModel
from backend.schemas.critic import CriticAssessmentPayload
from backend.storage.base import StorageAdapter
from backend.storage.memo_repository import MemoRepository
from backend.storage.models import StoredMemoRecord, StoredWorkflowRecord
from backend.storage.run_repository import RunRepository
from backend.services.agent_orchestration_service import AgentOrchestrationService
from backend.services.memo_assembly_service import MemoAssemblyService
from backend.services.run_management_service import RunManagementService

logger = get_logger(__name__)


class UnderwritingRunResult(StrictModel):
    """Structured runtime result returned by the underwriting service."""

    workflow: StoredWorkflowRecord = Field(..., description="Persisted workflow record for the completed run.")
    memo: StoredMemoRecord = Field(..., description="Persisted memo artifact generated during the run.")
    critic_assessment: CriticAssessmentPayload | None = Field(
        default=None,
        description="Critic assessment generated during the orchestration run.",
    )


@dataclass(slots=True)
class UnderwritingService:
    """Coordinate deal lookup, agent orchestration, memo assembly, and persistence."""

    storage: StorageAdapter
    run_repository: RunRepository
    memo_repository: MemoRepository
    agent_orchestration_service: AgentOrchestrationService
    run_management_service: RunManagementService
    memo_assembly_service: MemoAssemblyService

    def run_underwriting(
        self,
        *,
        deal_id: str,
        requested_agents: list[str] | None = None,
        requested_outputs: list[str] | None = None,
        force_rerun: bool = False,
    ) -> UnderwritingRunResult:
        """Execute the local agent graph and persist its workflow and memo artifacts."""

        deal = self.storage.get_deal(deal_id)
        if deal is None:
            raise NotFoundError(f"Deal '{deal_id}' was not found.")
        if not deal.registered_document_ids:
            raise ContractValidationError(
                f"Deal '{deal_id}' has no registered documents. Upload or register source documents before underwriting."
            )
        registered_documents = self.storage.list_documents(deal_id=deal_id)
        if len(registered_documents) != len(deal.registered_document_ids):
            raise ExtractionError(
                f"Deal '{deal_id}' references document identifiers that are not fully persisted in storage."
            )
        empty_documents = [document.document_id for document in registered_documents if not document.sections or not document.raw_text.strip()]
        if empty_documents:
            raise ExtractionError(
                f"Deal '{deal_id}' contains documents without grounded evidence chunks: {empty_documents}."
            )
        incomplete_sections: list[str] = []
        for document in registered_documents:
            for section in document.sections:
                if (
                    not section.text.strip()
                    or not section.source_document
                    or section.page_number is None
                    or section.document_type is None
                    or not section.title
                    or not section.extraction_method
                    or section.citation.page_number is None
                    or not section.citation.extraction_method
                ):
                    incomplete_sections.append(f"{document.document_id}:{section.section_id}")
        if incomplete_sections:
            raise ExtractionError(
                f"Deal '{deal_id}' contains chunks missing grounded provenance fields: {incomplete_sections}."
            )
        log_event(
            logger,
            logging.INFO,
            "underwriting_run_received",
            deal_id=deal_id,
            requested_agents=requested_agents or [],
            requested_outputs=requested_outputs or [],
            force_rerun=force_rerun,
        )

        workflow_id, request_id, trace_id, idempotency_key = self.run_management_service.new_workflow_identity()
        with trace_scope(request_id=request_id, trace_id=trace_id, workflow_id=workflow_id):
            log_event(
                logger,
                logging.INFO,
                "underwriting_run_started",
                deal_id=deal_id,
                workflow_id=workflow_id,
            )
            current_stage = "agent_orchestration"
            try:
                orchestration_execution = self.agent_orchestration_service.execute_underwriting_agents(
                    deal=deal,
                    workflow_id=workflow_id,
                    request_id=request_id,
                    trace_id=trace_id,
                    idempotency_key=idempotency_key,
                    requested_agents=requested_agents,
                    requested_outputs=requested_outputs,
                )
                orchestrator_response = orchestration_execution.response
                current_stage = "workflow_creation"
                workflow = self.run_management_service.create_workflow(
                    deal=deal,
                    workflow_id=workflow_id,
                    request_id=request_id,
                    trace_id=trace_id,
                    idempotency_key=idempotency_key,
                    orchestration=orchestrator_response.payload,
                    requested_agents=requested_agents or orchestrator_response.payload.agent_execution_order,
                    requested_outputs=requested_outputs or orchestrator_response.payload.required_artifacts,
                    source_document_ids=deal.registered_document_ids,
                )
                current_stage = "artifact_persistence"
                stored_artifacts = [
                    self.run_repository.save_extracted_output(artifact)
                    for artifact in orchestration_execution.extracted_outputs
                ]
                workflow = self.run_repository.save_workflow(
                    workflow.model_copy(
                        update={
                            "extracted_output_ids": [artifact.artifact_id for artifact in stored_artifacts],
                            "warnings": deduplicate_preserve_order([*workflow.warnings, *orchestrator_response.warnings]),
                        },
                        deep=True,
                    )
                )

                current_stage = "memo_assembly"
                memo_record = self.memo_assembly_service.assemble_memo(
                    deal=deal,
                    workflow=workflow,
                    orchestrator_response=orchestrator_response,
                    extracted_outputs=stored_artifacts,
                    force_rerun=force_rerun,
                )
                current_stage = "memo_persistence"
                stored_memo = self.memo_repository.save(memo_record)
                current_stage = "workflow_completion"
                completed_workflow = self.run_management_service.complete_workflow(workflow, memo_id=stored_memo.memo_id)
                log_event(
                    logger,
                    logging.INFO,
                    "underwriting_run_completed",
                    deal_id=deal_id,
                    workflow_id=workflow_id,
                    memo_id=stored_memo.memo_id,
                    artifact_count=len(stored_artifacts),
                )
            except Exception as exc:
                logger.exception(
                    "underwriting_run_failed",
                    extra={
                        "event": "underwriting_run_failed",
                        "request_id": request_id,
                        "trace_id": trace_id,
                        "workflow_id": workflow_id,
                        "structured_fields": {
                            "stage": current_stage,
                            "function_name": "UnderwritingService.run_underwriting",
                            "error_type": exc.__class__.__name__,
                            "error_message": str(exc),
                            "deal_id": deal.deal_id,
                            "borrower_id": deal.borrower_id,
                            "requested_agents": requested_agents or [],
                            "requested_outputs": requested_outputs or [],
                            "registered_document_ids": list(deal.registered_document_ids),
                            "document_file_names": [document.file_name for document in registered_documents],
                            "document_storage_uris": [
                                document.storage_uri for document in registered_documents if document.storage_uri
                            ],
                        },
                    },
                    exc_info=exc,
                )
                raise
        return UnderwritingRunResult(
            workflow=completed_workflow,
            memo=stored_memo,
            critic_assessment=orchestrator_response.payload.critic_assessment,
        )
