"""Simple JSON file-backed development storage adapter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.common.enums import StorageBackendKind
from backend.common.exceptions import StorageError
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


class FileBackedStorageAdapter(StorageAdapter):
    """Persist development artifacts as JSON files under a local data directory."""

    backend_name = StorageBackendKind.FILE_BACKED

    def __init__(self, base_directory: str | Path) -> None:
        self._base_directory = Path(base_directory).resolve()
        self._base_directory.mkdir(parents=True, exist_ok=True)
        self._entity_directories = {
            "deals": self._ensure_entity_directory("deals"),
            "documents": self._ensure_entity_directory("documents"),
            "uploads": self._ensure_entity_directory("uploads"),
            "workflows": self._ensure_entity_directory("workflows"),
            "artifacts": self._ensure_entity_directory("artifacts"),
            "memos": self._ensure_entity_directory("memos"),
            "analyst_actions": self._ensure_entity_directory("analyst_actions"),
        }

    def healthcheck(self) -> dict[str, str]:
        return {
            "status": "available",
            "backend": self.backend_name.value,
            "base_directory": str(self._base_directory),
        }

    def save_deal(self, deal: StoredDealRecord) -> StoredDealRecord:
        return self._save_model("deals", deal.deal_id, deal, StoredDealRecord)

    def get_deal(self, deal_id: str) -> StoredDealRecord | None:
        return self._load_model("deals", deal_id, StoredDealRecord)

    def list_deals(self) -> list[StoredDealRecord]:
        return self._list_models("deals", StoredDealRecord)

    def save_document(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        return self._save_model("documents", document.document_id, document, StoredDocumentRecord)

    def get_document(self, document_id: str) -> StoredDocumentRecord | None:
        return self._load_model("documents", document_id, StoredDocumentRecord)

    def list_documents(self, *, deal_id: str | None = None) -> list[StoredDocumentRecord]:
        records = self._list_models("documents", StoredDocumentRecord)
        if deal_id is None:
            return records
        return [record for record in records if record.deal_id == deal_id]

    def save_uploaded_object(self, uploaded_object: StoredUploadedObjectRecord) -> StoredUploadedObjectRecord:
        return self._save_model("uploads", uploaded_object.object_id, uploaded_object, StoredUploadedObjectRecord)

    def get_uploaded_object(self, object_id: str) -> StoredUploadedObjectRecord | None:
        return self._load_model("uploads", object_id, StoredUploadedObjectRecord)

    def list_uploaded_objects(
        self,
        *,
        deal_id: str | None = None,
        document_id: str | None = None,
    ) -> list[StoredUploadedObjectRecord]:
        records = self._list_models("uploads", StoredUploadedObjectRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        if document_id is not None:
            records = [record for record in records if record.document_id == document_id]
        return records

    def save_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        return self._save_model("workflows", workflow.workflow_id, workflow, StoredWorkflowRecord)

    def get_workflow(self, workflow_id: str) -> StoredWorkflowRecord | None:
        return self._load_model("workflows", workflow_id, StoredWorkflowRecord)

    def list_workflows(self, *, deal_id: str | None = None) -> list[StoredWorkflowRecord]:
        records = self._list_models("workflows", StoredWorkflowRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def save_extracted_output(self, artifact: StoredExtractedOutputRecord) -> StoredExtractedOutputRecord:
        return self._save_model("artifacts", artifact.artifact_id, artifact, StoredExtractedOutputRecord)

    def get_extracted_output(self, artifact_id: str) -> StoredExtractedOutputRecord | None:
        return self._load_model("artifacts", artifact_id, StoredExtractedOutputRecord)

    def list_extracted_outputs(
        self,
        *,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredExtractedOutputRecord]:
        records = self._list_models("artifacts", StoredExtractedOutputRecord)
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def save_memo(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        return self._save_model("memos", memo.memo_id, memo, StoredMemoRecord)

    def get_memo(self, memo_id: str) -> StoredMemoRecord | None:
        return self._load_model("memos", memo_id, StoredMemoRecord)

    def list_memos(
        self,
        *,
        deal_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[StoredMemoRecord]:
        records = self._list_models("memos", StoredMemoRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        return records

    def save_analyst_action(self, action: StoredAnalystActionRecord) -> StoredAnalystActionRecord:
        return self._save_model("analyst_actions", action.action_id, action, StoredAnalystActionRecord)

    def get_analyst_action(self, action_id: str) -> StoredAnalystActionRecord | None:
        return self._load_model("analyst_actions", action_id, StoredAnalystActionRecord)

    def list_analyst_actions(
        self,
        *,
        memo_id: str | None = None,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredAnalystActionRecord]:
        records = self._list_models("analyst_actions", StoredAnalystActionRecord)
        if memo_id is not None:
            records = [record for record in records if record.memo_id == memo_id]
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def _ensure_entity_directory(self, entity_name: str) -> Path:
        entity_directory = self._base_directory / entity_name
        entity_directory.mkdir(parents=True, exist_ok=True)
        return entity_directory

    def _save_model(self, entity_name: str, record_id: str, model: Any, model_type: Any):
        tenant_directory = self._entity_directories[entity_name] / getattr(model, "tenant_id", get_current_tenant_id())
        tenant_directory.mkdir(parents=True, exist_ok=True)
        file_path = tenant_directory / f"{record_id}.json"
        try:
            file_path.write_text(json.dumps(model.model_dump(mode="json"), indent=2), encoding="utf-8")
            return model_type.model_validate_json(file_path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise StorageError(f"Failed to persist {entity_name[:-1]} '{record_id}' to file-backed storage.") from exc

    def _load_model(self, entity_name: str, record_id: str, model_type: Any):
        file_path = self._entity_directories[entity_name] / get_current_tenant_id() / f"{record_id}.json"
        if not file_path.exists():
            return None
        try:
            return model_type.model_validate_json(file_path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise StorageError(f"Failed to read {entity_name[:-1]} '{record_id}' from file-backed storage.") from exc

    def _list_models(self, entity_name: str, model_type: Any):
        entity_directory = self._entity_directories[entity_name] / get_current_tenant_id()
        records = []
        if not entity_directory.exists():
            return records
        try:
            for file_path in sorted(entity_directory.glob("*.json")):
                records.append(model_type.model_validate_json(file_path.read_text(encoding="utf-8")))
        except OSError as exc:
            raise StorageError(f"Failed to list persisted {entity_name} from file-backed storage.") from exc
        return records
