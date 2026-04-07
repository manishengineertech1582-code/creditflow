"""SQLite-backed storage adapter for durable single-instance pilot environments."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock
from typing import Any

from backend.common.enums import StorageBackendKind
from backend.common.exceptions import StorageError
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


class SQLiteStorageAdapter(StorageAdapter):
    """Durable JSON-over-SQLite adapter for single-instance local and pilot deployments."""

    backend_name = StorageBackendKind.SQLITE

    def __init__(self, database_path: str | Path) -> None:
        self._database_path = Path(database_path).resolve()
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._initialize_database()

    def healthcheck(self) -> dict[str, str]:
        return {
            "status": "available",
            "backend": self.backend_name.value,
            "database_path": str(self._database_path),
            "tenant_isolation": "enforced",
        }

    def save_deal(self, deal: StoredDealRecord) -> StoredDealRecord:
        return self._save_record("deals", deal.deal_id, deal, StoredDealRecord)

    def get_deal(self, deal_id: str) -> StoredDealRecord | None:
        return self._get_record("deals", deal_id, StoredDealRecord)

    def list_deals(self) -> list[StoredDealRecord]:
        return self._list_records("deals", StoredDealRecord)

    def save_document(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        return self._save_record("documents", document.document_id, document, StoredDocumentRecord)

    def get_document(self, document_id: str) -> StoredDocumentRecord | None:
        return self._get_record("documents", document_id, StoredDocumentRecord)

    def list_documents(self, *, deal_id: str | None = None) -> list[StoredDocumentRecord]:
        records = self._list_records("documents", StoredDocumentRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def save_uploaded_object(self, uploaded_object: StoredUploadedObjectRecord) -> StoredUploadedObjectRecord:
        return self._save_record("uploads", uploaded_object.object_id, uploaded_object, StoredUploadedObjectRecord)

    def get_uploaded_object(self, object_id: str) -> StoredUploadedObjectRecord | None:
        return self._get_record("uploads", object_id, StoredUploadedObjectRecord)

    def list_uploaded_objects(
        self,
        *,
        deal_id: str | None = None,
        document_id: str | None = None,
    ) -> list[StoredUploadedObjectRecord]:
        records = self._list_records("uploads", StoredUploadedObjectRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        if document_id is not None:
            records = [record for record in records if record.document_id == document_id]
        return records

    def save_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        return self._save_record("workflows", workflow.workflow_id, workflow, StoredWorkflowRecord)

    def get_workflow(self, workflow_id: str) -> StoredWorkflowRecord | None:
        return self._get_record("workflows", workflow_id, StoredWorkflowRecord)

    def list_workflows(self, *, deal_id: str | None = None) -> list[StoredWorkflowRecord]:
        records = self._list_records("workflows", StoredWorkflowRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def save_extracted_output(self, artifact: StoredExtractedOutputRecord) -> StoredExtractedOutputRecord:
        return self._save_record("artifacts", artifact.artifact_id, artifact, StoredExtractedOutputRecord)

    def get_extracted_output(self, artifact_id: str) -> StoredExtractedOutputRecord | None:
        return self._get_record("artifacts", artifact_id, StoredExtractedOutputRecord)

    def list_extracted_outputs(
        self,
        *,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredExtractedOutputRecord]:
        records = self._list_records("artifacts", StoredExtractedOutputRecord)
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def save_memo(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        return self._save_record("memos", memo.memo_id, memo, StoredMemoRecord)

    def get_memo(self, memo_id: str) -> StoredMemoRecord | None:
        return self._get_record("memos", memo_id, StoredMemoRecord)

    def list_memos(
        self,
        *,
        deal_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[StoredMemoRecord]:
        records = self._list_records("memos", StoredMemoRecord)
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        return records

    def save_analyst_action(self, action: StoredAnalystActionRecord) -> StoredAnalystActionRecord:
        return self._save_record("analyst_actions", action.action_id, action, StoredAnalystActionRecord)

    def get_analyst_action(self, action_id: str) -> StoredAnalystActionRecord | None:
        return self._get_record("analyst_actions", action_id, StoredAnalystActionRecord)

    def list_analyst_actions(
        self,
        *,
        memo_id: str | None = None,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredAnalystActionRecord]:
        records = self._list_records("analyst_actions", StoredAnalystActionRecord)
        if memo_id is not None:
            records = [record for record in records if record.memo_id == memo_id]
        if workflow_id is not None:
            records = [record for record in records if record.workflow_id == workflow_id]
        if deal_id is not None:
            records = [record for record in records if record.deal_id == deal_id]
        return records

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def _initialize_database(self) -> None:
        statements = [
            (
                "CREATE TABLE IF NOT EXISTS deals ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS documents ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS uploads ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS workflows ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS artifacts ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS memos ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
            (
                "CREATE TABLE IF NOT EXISTS analyst_actions ("
                "tenant_id TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                "PRIMARY KEY (tenant_id, record_id))"
            ),
        ]
        try:
            with self._connect() as connection:
                for statement in statements:
                    connection.execute(statement)
                connection.commit()
        except sqlite3.DatabaseError as exc:
            raise StorageError(f"Failed to initialize SQLite storage at '{self._database_path}'.") from exc

    def _save_record(self, table_name: str, record_id: str, model: Any, model_type: Any):
        payload = model.model_dump_json()
        tenant_id = getattr(model, "tenant_id", self.current_tenant_id())
        try:
            with self._lock, self._connect() as connection:
                connection.execute(
                    (
                        f"INSERT INTO {table_name} (tenant_id, record_id, payload) VALUES (?, ?, ?) "
                        "ON CONFLICT(tenant_id, record_id) DO UPDATE SET payload = excluded.payload"
                    ),
                    (tenant_id, record_id, payload),
                )
                connection.commit()
        except sqlite3.DatabaseError as exc:
            raise StorageError(f"Failed to persist '{record_id}' in SQLite table '{table_name}'.") from exc
        return model_type.model_validate_json(payload)

    def _get_record(self, table_name: str, record_id: str, model_type: Any):
        try:
            with self._lock, self._connect() as connection:
                row = connection.execute(
                    f"SELECT payload FROM {table_name} WHERE tenant_id = ? AND record_id = ?",
                    (self.current_tenant_id(), record_id),
                ).fetchone()
        except sqlite3.DatabaseError as exc:
            raise StorageError(f"Failed to read '{record_id}' from SQLite table '{table_name}'.") from exc
        if row is None:
            return None
        return model_type.model_validate_json(str(row["payload"]))

    def _list_records(self, table_name: str, model_type: Any):
        try:
            with self._lock, self._connect() as connection:
                rows = connection.execute(
                    f"SELECT payload FROM {table_name} WHERE tenant_id = ? ORDER BY record_id",
                    (self.current_tenant_id(),),
                ).fetchall()
        except sqlite3.DatabaseError as exc:
            raise StorageError(f"Failed to list records from SQLite table '{table_name}'.") from exc
        return [model_type.model_validate_json(str(row["payload"])) for row in rows]
