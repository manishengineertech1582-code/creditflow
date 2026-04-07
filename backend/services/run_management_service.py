"""Workflow record management for grounded underwriting runtime execution."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.common.auth import get_authenticated_actor
from backend.common.enums import WorkflowStatus
from backend.common.ids import new_idempotency_key, new_request_id, new_trace_id, new_workflow_id
from backend.common.logging import get_logger, log_event
from backend.common.time import utc_now
from backend.common.trace import get_trace_context
from backend.config.models import ApplicationConfig
from backend.schemas.orchestration import OrchestrationPayload
from backend.storage.base import StorageAdapter
from backend.storage.models import StoredDealRecord, StoredWorkflowRecord

logger = get_logger(__name__)


@dataclass(slots=True)
class RunManagementService:
    """Creates and updates workflow records for grounded underwriting runs."""

    config: ApplicationConfig
    storage: StorageAdapter

    def new_workflow_identity(self) -> tuple[str, str, str, str]:
        """Create the identifiers required for a new underwriting workflow."""

        trace_context = get_trace_context()
        workflow_id = new_workflow_id()
        request_id = trace_context.request_id or new_request_id("run")
        trace_id = trace_context.trace_id or new_trace_id()
        idempotency_key = new_idempotency_key(self.config.workflow.idempotency_namespace, request_id, "underwriting")
        log_event(
            logger,
            logging.INFO,
            "workflow_identity_created",
            workflow_id=workflow_id,
            request_id=request_id,
            trace_id=trace_id,
        )
        return workflow_id, request_id, trace_id, idempotency_key

    def create_workflow(
        self,
        *,
        deal: StoredDealRecord,
        workflow_id: str,
        request_id: str,
        trace_id: str | None,
        idempotency_key: str,
        orchestration: OrchestrationPayload,
        requested_agents: list[str],
        requested_outputs: list[str],
        source_document_ids: list[str] | None = None,
    ) -> StoredWorkflowRecord:
        """Persist a newly created workflow in a running state."""

        now = utc_now()
        actor = get_authenticated_actor()
        workflow = StoredWorkflowRecord(
            workflow_id=workflow_id,
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            request_id=request_id,
            trace_id=trace_id,
            session_id=actor.session_id if actor is not None else None,
            initiated_by_actor_id=actor.actor_id if actor is not None else None,
            idempotency_key=idempotency_key,
            status=WorkflowStatus.RUNNING,
            requested_agents=requested_agents,
            requested_outputs=requested_outputs,
            source_document_ids=list(source_document_ids or deal.registered_document_ids),
            orchestration=orchestration,
            created_at=now,
            updated_at=now,
            placeholder_execution=False,
            warnings=[],
        )
        log_event(
            logger,
            logging.INFO,
            "workflow_created",
            workflow_id=workflow_id,
            deal_id=deal.deal_id,
            requested_agent_count=len(requested_agents),
            actor_id=actor.actor_id if actor is not None else None,
        )
        return self.storage.save_workflow(workflow)

    def complete_workflow(self, workflow: StoredWorkflowRecord, *, memo_id: str) -> StoredWorkflowRecord:
        """Mark a workflow as completed once grounded memo artifacts are stored."""

        updated = workflow.model_copy(
            update={
                "status": WorkflowStatus.COMPLETED,
                "memo_id": memo_id,
                "updated_at": utc_now(),
            },
            deep=True,
        )
        log_event(
            logger,
            logging.INFO,
            "workflow_completed",
            workflow_id=workflow.workflow_id,
            memo_id=memo_id,
        )
        return self.storage.save_workflow(updated)
