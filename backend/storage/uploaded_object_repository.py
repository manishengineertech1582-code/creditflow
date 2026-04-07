"""Repository wrapper for persisted uploaded document objects."""

from __future__ import annotations

from dataclasses import dataclass

from backend.storage.base import StorageAdapter
from backend.storage.models import StoredUploadedObjectRecord


@dataclass(slots=True)
class UploadedObjectRepository:
    """Encapsulate uploaded-object persistence and retrieval."""

    storage: StorageAdapter

    def save(self, uploaded_object: StoredUploadedObjectRecord) -> StoredUploadedObjectRecord:
        """Persist an uploaded document object."""

        return self.storage.save_uploaded_object(uploaded_object)

    def get(self, object_id: str) -> StoredUploadedObjectRecord | None:
        """Fetch an uploaded document object by identifier."""

        return self.storage.get_uploaded_object(object_id)

    def list_for_deal(self, deal_id: str) -> list[StoredUploadedObjectRecord]:
        """Return uploaded document objects associated with a deal."""

        return self.storage.list_uploaded_objects(deal_id=deal_id)
