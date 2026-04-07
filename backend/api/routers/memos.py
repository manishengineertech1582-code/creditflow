"""Memo retrieval routes for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_memo_service
from backend.api.models import AnalystActionResponse, MemoRetrievalResponse
from backend.services import MemoService
from backend.storage.models import StoredAnalystActionRecord

router = APIRouter(tags=["memos"])


def _to_analyst_action_response(record: StoredAnalystActionRecord) -> AnalystActionResponse:
    return AnalystActionResponse(
        action_id=record.action_id,
        memo_id=record.memo_id,
        workflow_id=record.workflow_id,
        deal_id=record.deal_id,
        actor_id=record.actor_id,
        actor_name=record.actor_name,
        actor_roles=list(record.actor_roles),
        decision=record.decision,
        subject_type=record.subject_type,
        subject_id=record.subject_id,
        rationale=record.rationale,
        edited_payload=dict(record.edited_payload),
        created_at=record.created_at,
    )


@router.get("/memos/{memo_id}", response_model=MemoRetrievalResponse)
def get_memo(memo_id: str, service: MemoService = Depends(get_memo_service)) -> MemoRetrievalResponse:
    """Fetch a persisted memo artifact from development storage."""

    result = service.get_memo(memo_id)
    return MemoRetrievalResponse(
        memo_id=result.memo.memo_id,
        workflow_id=result.memo.workflow_id,
        deal_id=result.memo.deal_id,
        borrower_id=result.memo.borrower_id,
        status=result.memo.status,
        payload=result.memo.payload,
        critic_assessment=result.critic_assessment,
        analyst_actions=[_to_analyst_action_response(record) for record in result.analyst_actions],
        placeholder_output=result.memo.placeholder_output,
        created_at=result.memo.created_at,
    )
