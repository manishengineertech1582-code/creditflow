"""Protected analyst-action routes for the CreditFlow backend runtime."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from backend.api.auth import AuthenticatedActor, require_roles
from backend.api.dependencies import get_analyst_action_service
from backend.api.models import AnalystActionRequest, AnalystActionResponse
from backend.common.enums import ActorRole
from backend.services import AnalystActionService
from backend.storage.models import StoredAnalystActionRecord

router = APIRouter(tags=["analyst_actions"])


def _to_response(record: StoredAnalystActionRecord) -> AnalystActionResponse:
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


@router.post(
    "/memos/{memo_id}/analyst-actions",
    response_model=AnalystActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_analyst_action(
    memo_id: str,
    payload: AnalystActionRequest,
    actor: AuthenticatedActor = Depends(require_roles(ActorRole.ANALYST, ActorRole.ADMIN)),
    service: AnalystActionService = Depends(get_analyst_action_service),
) -> AnalystActionResponse:
    """Persist an analyst action against a memo or memo subsection."""

    record = service.record_action(
        memo_id=memo_id,
        actor=actor,
        decision=payload.decision,
        subject_type=payload.subject_type,
        subject_id=payload.subject_id,
        rationale=payload.rationale,
        edited_payload=payload.edited_payload,
    )
    return _to_response(record)


@router.get("/memos/{memo_id}/analyst-actions", response_model=list[AnalystActionResponse])
def list_analyst_actions(
    memo_id: str,
    actor: AuthenticatedActor = Depends(require_roles(ActorRole.ANALYST, ActorRole.ADMIN, ActorRole.VIEWER)),
    service: AnalystActionService = Depends(get_analyst_action_service),
) -> list[AnalystActionResponse]:
    """List persisted analyst actions for a memo."""

    del actor
    return [_to_response(record) for record in service.list_actions(memo_id)]
