"""Repository wrapper for underwriting workflows and extracted outputs."""

from __future__ import annotations

from dataclasses import dataclass

from backend.storage.base import StorageAdapter
from backend.storage.models import StoredExtractedOutputRecord, StoredWorkflowRecord


@dataclass(slots=True)
class RunRepository:
    """Encapsulate workflow and extracted-output persistence."""

    storage: StorageAdapter

    def save_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        """Persist a workflow record."""

        return self.storage.save_workflow(workflow)

    def get_workflow(self, workflow_id: str) -> StoredWorkflowRecord | None:
        """Fetch a workflow by identifier."""

        return self.storage.get_workflow(workflow_id)

    def update_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        """Persist an updated workflow record."""

        return self.storage.save_workflow(workflow)

    def save_extracted_output(self, artifact: StoredExtractedOutputRecord) -> StoredExtractedOutputRecord:
        """Persist an extracted output artifact."""

        return self.storage.save_extracted_output(artifact)

    def list_extracted_outputs(
        self,
        *,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredExtractedOutputRecord]:
        """List extracted output artifacts for a workflow or deal."""

        return self.storage.list_extracted_outputs(workflow_id=workflow_id, deal_id=deal_id)
