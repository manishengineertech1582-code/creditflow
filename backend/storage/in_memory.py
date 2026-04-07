"""In-memory development storage adapter for runtime flows."""

from __future__ import annotations

from threading import RLock

from backend.common.enums import StorageBackendKind
from backend.common.tenancy import get_current_tenant_id
from backend.storage.base import StorageAdapter
from backend.storage.models import (
    StoredAnalystActionRecord,
    StoredDealRecord,
    StoredDocumentRecord,
    StoredExtractedOutputRecord,
    StoredMemoRecord,
    StoredUploadedObjectRecord,
    StoredWorkflowRecord,
)


class InMemoryStorageAdapter(StorageAdapter):
    """Thread-safe in-memory adapter suitable for local development and tests."""

    backend_name = StorageBackendKind.IN_MEMORY

    def __init__(self) -> None:
        self._lock = RLock()
        self._deals: dict[tuple[str, str], StoredDealRecord] = {}
        self._documents: dict[tuple[str, str], StoredDocumentRecord] = {}
        self._uploaded_objects: dict[tuple[str, str], StoredUploadedObjectRecord] = {}
        self._workflows: dict[tuple[str, str], StoredWorkflowRecord] = {}
        self._extracted_outputs: dict[tuple[str, str], StoredExtractedOutputRecord] = {}
        self._memos: dict[tuple[str, str], StoredMemoRecord] = {}
        self._analyst_actions: dict[tuple[str, str], StoredAnalystActionRecord] = {}

    def healthcheck(self) -> dict[str, str]:
        return {
            "status": "available",
            "backend": self.backend_name.value,
            "documents": str(len(self._documents)),
            "uploads": str(len(self._uploaded_objects)),
            "workflows": str(len(self._workflows)),
            "memos": str(len(self._memos)),
            "analyst_actions": str(len(self._analyst_actions)),
        }

    def save_deal(self, deal: StoredDealRecord) -> StoredDealRecord:
        with self._lock:
            stored = deal.model_copy(deep=True)
            self._deals[(stored.tenant_id, stored.deal_id)] = stored
            return stored.model_copy(deep=True)

    def get_deal(self, deal_id: str) -> StoredDealRecord | None:
        with self._lock:
            record = self._deals.get((get_current_tenant_id(), deal_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_deals(self) -> list[StoredDealRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [record for (record_tenant, _), record in self._deals.items() if record_tenant == tenant_id]
            return [record.model_copy(deep=True) for record in sorted(records, key=lambda item: item.deal_id)]

    def save_document(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        with self._lock:
            stored = document.model_copy(deep=True)
            self._documents[(stored.tenant_id, stored.document_id)] = stored
            return stored.model_copy(deep=True)

    def get_document(self, document_id: str) -> StoredDocumentRecord | None:
        with self._lock:
            record = self._documents.get((get_current_tenant_id(), document_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_documents(self, *, deal_id: str | None = None) -> list[StoredDocumentRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [record for (record_tenant, _), record in self._documents.items() if record_tenant == tenant_id]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            return [record.model_copy(deep=True) for record in records]

    def save_uploaded_object(self, uploaded_object: StoredUploadedObjectRecord) -> StoredUploadedObjectRecord:
        with self._lock:
            stored = uploaded_object.model_copy(deep=True)
            self._uploaded_objects[(stored.tenant_id, stored.object_id)] = stored
            return stored.model_copy(deep=True)

    def get_uploaded_object(self, object_id: str) -> StoredUploadedObjectRecord | None:
        with self._lock:
            record = self._uploaded_objects.get((get_current_tenant_id(), object_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_uploaded_objects(
        self,
        *,
        deal_id: str | None = None,
        document_id: str | None = None,
    ) -> list[StoredUploadedObjectRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [
                record for (record_tenant, _), record in self._uploaded_objects.items() if record_tenant == tenant_id
            ]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            if document_id is not None:
                records = [record for record in records if record.document_id == document_id]
            return [record.model_copy(deep=True) for record in records]

    def save_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        with self._lock:
            stored = workflow.model_copy(deep=True)
            self._workflows[(stored.tenant_id, stored.workflow_id)] = stored
            return stored.model_copy(deep=True)

    def get_workflow(self, workflow_id: str) -> StoredWorkflowRecord | None:
        with self._lock:
            record = self._workflows.get((get_current_tenant_id(), workflow_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_workflows(self, *, deal_id: str | None = None) -> list[StoredWorkflowRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [record for (record_tenant, _), record in self._workflows.items() if record_tenant == tenant_id]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            return [record.model_copy(deep=True) for record in records]

    def save_extracted_output(self, artifact: StoredExtractedOutputRecord) -> StoredExtractedOutputRecord:
        with self._lock:
            stored = artifact.model_copy(deep=True)
            self._extracted_outputs[(stored.tenant_id, stored.artifact_id)] = stored
            return stored.model_copy(deep=True)

    def get_extracted_output(self, artifact_id: str) -> StoredExtractedOutputRecord | None:
        with self._lock:
            record = self._extracted_outputs.get((get_current_tenant_id(), artifact_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_extracted_outputs(
        self,
        *,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredExtractedOutputRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [
                record for (record_tenant, _), record in self._extracted_outputs.items() if record_tenant == tenant_id
            ]
            if workflow_id is not None:
                records = [record for record in records if record.workflow_id == workflow_id]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            return [record.model_copy(deep=True) for record in records]

    def save_memo(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        with self._lock:
            stored = memo.model_copy(deep=True)
            self._memos[(stored.tenant_id, stored.memo_id)] = stored
            return stored.model_copy(deep=True)

    def get_memo(self, memo_id: str) -> StoredMemoRecord | None:
        with self._lock:
            record = self._memos.get((get_current_tenant_id(), memo_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_memos(
        self,
        *,
        deal_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[StoredMemoRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [record for (record_tenant, _), record in self._memos.items() if record_tenant == tenant_id]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            if workflow_id is not None:
                records = [record for record in records if record.workflow_id == workflow_id]
            return [record.model_copy(deep=True) for record in records]

    def save_analyst_action(self, action: StoredAnalystActionRecord) -> StoredAnalystActionRecord:
        with self._lock:
            stored = action.model_copy(deep=True)
            self._analyst_actions[(stored.tenant_id, stored.action_id)] = stored
            return stored.model_copy(deep=True)

    def get_analyst_action(self, action_id: str) -> StoredAnalystActionRecord | None:
        with self._lock:
            record = self._analyst_actions.get((get_current_tenant_id(), action_id))
            return record.model_copy(deep=True) if record is not None else None

    def list_analyst_actions(
        self,
        *,
        memo_id: str | None = None,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredAnalystActionRecord]:
        with self._lock:
            tenant_id = get_current_tenant_id()
            records = [
                record for (record_tenant, _), record in self._analyst_actions.items() if record_tenant == tenant_id
            ]
            if memo_id is not None:
                records = [record for record in records if record.memo_id == memo_id]
            if workflow_id is not None:
                records = [record for record in records if record.workflow_id == workflow_id]
            if deal_id is not None:
                records = [record for record in records if record.deal_id == deal_id]
            return [record.model_copy(deep=True) for record in records]
