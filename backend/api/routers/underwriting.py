"""Underwriting runtime routes for the CreditFlow backend."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from backend.api.dependencies import get_underwriting_service
from backend.api.models import UnderwritingRunRequest, UnderwritingRunResponse
from backend.services import UnderwritingService

router = APIRouter(tags=["underwriting"])


@router.post("/underwriting/runs", response_model=UnderwritingRunResponse, status_code=status.HTTP_201_CREATED)
def run_underwriting(
    payload: UnderwritingRunRequest,
    service: UnderwritingService = Depends(get_underwriting_service),
) -> UnderwritingRunResponse:
    """Execute the local agent-orchestrated underwriting workflow and return typed development output."""

    result = service.run_underwriting(
        deal_id=payload.deal_id,
        requested_agents=payload.requested_agents,
        requested_outputs=payload.requested_outputs,
        force_rerun=payload.force_rerun,
    )
    return UnderwritingRunResponse(
        workflow_id=result.workflow.workflow_id,
        deal_id=result.workflow.deal_id,
        borrower_id=result.workflow.borrower_id,
        status=result.workflow.status,
        memo_id=result.memo.memo_id,
        orchestration=result.workflow.orchestration,
        memo=result.memo.payload,
        critic_assessment=result.critic_assessment,
        placeholder_output=result.memo.placeholder_output,
        warnings=result.workflow.warnings,
        created_at=result.workflow.created_at,
        completed_at=result.workflow.updated_at,
    )
