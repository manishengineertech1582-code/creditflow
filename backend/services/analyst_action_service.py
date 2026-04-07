"""Service layer for persisting analyst actions against memo artifacts."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.common.auth import AuthenticatedActor
from backend.common.enums import AnalystDecision, AnalystSubjectType
from backend.common.exceptions import ContractValidationError, NotFoundError
from backend.common.ids import new_prefixed_id
from backend.common.logging import get_logger, log_event
from backend.storage.analyst_action_repository import AnalystActionRepository
from backend.storage.memo_repository import MemoRepository
from backend.storage.models import StoredAnalystActionRecord

logger = get_logger(__name__)


@dataclass(slots=True)
class AnalystActionService:
    """Persist analyst accept, edit, and reject actions for memo review."""

    memo_repository: MemoRepository
    analyst_action_repository: AnalystActionRepository

    def record_action(
        self,
        *,
        memo_id: str,
        actor: AuthenticatedActor,
        decision: AnalystDecision,
        subject_type: AnalystSubjectType,
        subject_id: str | None,
        rationale: str | None,
        edited_payload: dict[str, object] | None,
    ) -> StoredAnalystActionRecord:
        """Persist a typed analyst action for a memo subject."""

        memo = self.memo_repository.get(memo_id)
        if memo is None:
            raise NotFoundError(f"Memo '{memo_id}' was not found.")
        normalized_edited_payload = dict(edited_payload or {})
        if decision == AnalystDecision.EDIT and not normalized_edited_payload:
            raise ContractValidationError("Edit actions must include a non-empty edited_payload.")
        record = self.analyst_action_repository.save(
            StoredAnalystActionRecord(
                action_id=new_prefixed_id("action"),
                memo_id=memo.memo_id,
                workflow_id=memo.workflow_id,
                deal_id=memo.deal_id,
                actor_id=actor.actor_id,
                actor_name=actor.display_name,
                actor_roles=list(actor.roles),
                decision=decision,
                subject_type=subject_type,
                subject_id=subject_id,
                rationale=rationale,
                edited_payload=normalized_edited_payload,
            )
        )
        log_event(
            logger,
            logging.INFO,
            "analyst_action_recorded",
            memo_id=memo_id,
            workflow_id=memo.workflow_id,
            actor_id=actor.actor_id,
            decision=decision.value,
            subject_type=subject_type.value,
            subject_id=subject_id,
        )
        return record

    def list_actions(self, memo_id: str) -> list[StoredAnalystActionRecord]:
        """Return all persisted analyst actions for a memo."""

        memo = self.memo_repository.get(memo_id)
        if memo is None:
            raise NotFoundError(f"Memo '{memo_id}' was not found.")
        return self.analyst_action_repository.list_for_memo(memo_id)
