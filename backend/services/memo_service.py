"""Memo retrieval service for persisted development artifacts."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import Field

from backend.common.exceptions import NotFoundError
from backend.common.logging import get_logger, log_event
from backend.schemas.common import StrictModel
from backend.schemas.critic import CriticAssessmentPayload
from backend.storage.analyst_action_repository import AnalystActionRepository
from backend.storage.memo_repository import MemoRepository
from backend.storage.models import StoredAnalystActionRecord, StoredExtractedOutputRecord, StoredMemoRecord
from backend.storage.run_repository import RunRepository

logger = get_logger(__name__)


class MemoRetrievalResult(StrictModel):
    """Structured memo retrieval result enriched with critic output."""

    memo: StoredMemoRecord = Field(..., description="Persisted memo artifact.")
    critic_assessment: CriticAssessmentPayload | None = Field(
        default=None,
        description="Critic assessment associated with the memo workflow when available.",
    )
    analyst_actions: list[StoredAnalystActionRecord] = Field(
        default_factory=list,
        description="Persisted analyst actions associated with the memo.",
    )


@dataclass(slots=True)
class MemoService:
    """Fetch persisted memo artifacts and workflow-linked critic output."""

    memo_repository: MemoRepository
    run_repository: RunRepository
    analyst_action_repository: AnalystActionRepository

    def get_memo(self, memo_id: str) -> MemoRetrievalResult:
        """Return a persisted memo plus critic findings when available."""

        memo = self.memo_repository.get(memo_id)
        if memo is None:
            raise NotFoundError(f"Memo '{memo_id}' was not found.")
        log_event(
            logger,
            logging.INFO,
            "memo_retrieved",
            memo_id=memo.memo_id,
            workflow_id=memo.workflow_id,
            deal_id=memo.deal_id,
        )
        return MemoRetrievalResult(
            memo=memo,
            critic_assessment=self._critic_assessment_for_workflow(memo.workflow_id),
            analyst_actions=self.analyst_action_repository.list_for_memo(memo.memo_id),
        )

    def _critic_assessment_for_workflow(self, workflow_id: str) -> CriticAssessmentPayload | None:
        """Return the critic payload attached to a completed workflow if present."""

        artifacts = self.run_repository.list_extracted_outputs(workflow_id=workflow_id)
        critic_artifact = next(
            (artifact for artifact in artifacts if artifact.artifact_type == "critic_assessment"),
            None,
        )
        if critic_artifact is None:
            return None
        return self._deserialize_critic_assessment(critic_artifact)

    def _deserialize_critic_assessment(
        self,
        artifact: StoredExtractedOutputRecord,
    ) -> CriticAssessmentPayload:
        """Hydrate a stored critic payload into the canonical schema."""

        return CriticAssessmentPayload.model_validate(artifact.payload)
