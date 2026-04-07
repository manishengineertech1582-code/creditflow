"""Abstract storage adapter contract for tenant-aware runtime services."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from backend.common.enums import StorageBackendKind
from backend.common.tenancy import get_current_tenant_id
from backend.storage.models import (
    StoredAnalystActionRecord,
    StoredDealRecord,
    StoredDocumentRecord,
    StoredExtractedOutputRecord,
    StoredMemoRecord,
    StoredUploadedObjectRecord,
    StoredWorkflowRecord,
)


class StorageAdapter(ABC):
    """Abstract persistence boundary used by runtime services."""

    backend_name: ClassVar[StorageBackendKind]

    @staticmethod
    def current_tenant_id() -> str:
        """Return the tenant identifier currently bound to execution context."""

        return get_current_tenant_id()

    @abstractmethod
    def healthcheck(self) -> dict[str, str]:
        """Return a small health payload for runtime diagnostics."""

    @abstractmethod
    def save_deal(self, deal: StoredDealRecord) -> StoredDealRecord:
        """Persist a deal record and return the stored snapshot."""

    @abstractmethod
    def get_deal(self, deal_id: str) -> StoredDealRecord | None:
        """Fetch a previously persisted deal record scoped to the current tenant."""

    @abstractmethod
    def list_deals(self) -> list[StoredDealRecord]:
        """List persisted deal records scoped to the current tenant."""

    @abstractmethod
    def save_document(self, document: StoredDocumentRecord) -> StoredDocumentRecord:
        """Persist a normalized document record and return the stored snapshot."""

    @abstractmethod
    def get_document(self, document_id: str) -> StoredDocumentRecord | None:
        """Fetch a previously persisted normalized document record scoped to the current tenant."""

    @abstractmethod
    def list_documents(self, *, deal_id: str | None = None) -> list[StoredDocumentRecord]:
        """List normalized document records, optionally scoped to a deal."""

    @abstractmethod
    def save_uploaded_object(self, uploaded_object: StoredUploadedObjectRecord) -> StoredUploadedObjectRecord:
        """Persist an uploaded document object and return the stored snapshot."""

    @abstractmethod
    def get_uploaded_object(self, object_id: str) -> StoredUploadedObjectRecord | None:
        """Fetch a previously persisted uploaded document object."""

    @abstractmethod
    def list_uploaded_objects(
        self,
        *,
        deal_id: str | None = None,
        document_id: str | None = None,
    ) -> list[StoredUploadedObjectRecord]:
        """List uploaded document objects, optionally scoped to a deal or document."""

    @abstractmethod
    def save_workflow(self, workflow: StoredWorkflowRecord) -> StoredWorkflowRecord:
        """Persist a workflow record and return the stored snapshot."""

    @abstractmethod
    def get_workflow(self, workflow_id: str) -> StoredWorkflowRecord | None:
        """Fetch a previously persisted workflow record scoped to the current tenant."""

    @abstractmethod
    def list_workflows(self, *, deal_id: str | None = None) -> list[StoredWorkflowRecord]:
        """List persisted workflows, optionally scoped to a deal."""

    @abstractmethod
    def save_extracted_output(self, artifact: StoredExtractedOutputRecord) -> StoredExtractedOutputRecord:
        """Persist an extracted output artifact and return the stored snapshot."""

    @abstractmethod
    def get_extracted_output(self, artifact_id: str) -> StoredExtractedOutputRecord | None:
        """Fetch a previously persisted extracted output artifact."""

    @abstractmethod
    def list_extracted_outputs(
        self,
        *,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredExtractedOutputRecord]:
        """List extracted output artifacts, optionally scoped to a workflow or deal."""

    @abstractmethod
    def save_memo(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        """Persist a memo record and return the stored snapshot."""

    @abstractmethod
    def get_memo(self, memo_id: str) -> StoredMemoRecord | None:
        """Fetch a previously persisted memo record scoped to the current tenant."""

    @abstractmethod
    def list_memos(
        self,
        *,
        deal_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[StoredMemoRecord]:
        """List persisted memos, optionally scoped to a deal or workflow."""

    @abstractmethod
    def save_analyst_action(self, action: StoredAnalystActionRecord) -> StoredAnalystActionRecord:
        """Persist an analyst action record and return the stored snapshot."""

    @abstractmethod
    def get_analyst_action(self, action_id: str) -> StoredAnalystActionRecord | None:
        """Fetch a previously persisted analyst action."""

    @abstractmethod
    def list_analyst_actions(
        self,
        *,
        memo_id: str | None = None,
        workflow_id: str | None = None,
        deal_id: str | None = None,
    ) -> list[StoredAnalystActionRecord]:
        """List persisted analyst actions, optionally scoped to a memo, workflow, or deal."""
