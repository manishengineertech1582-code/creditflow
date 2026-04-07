"""Repository wrapper for persisted memo artifacts."""

from __future__ import annotations

from dataclasses import dataclass

from backend.storage.base import StorageAdapter
from backend.storage.models import StoredMemoRecord


@dataclass(slots=True)
class MemoRepository:
    """Encapsulate memo persistence and retrieval."""

    storage: StorageAdapter

    def save(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        """Persist a memo artifact."""

        return self.storage.save_memo(memo)

    def get(self, memo_id: str) -> StoredMemoRecord | None:
        """Fetch a memo artifact by identifier."""

        return self.storage.get_memo(memo_id)

    def update(self, memo: StoredMemoRecord) -> StoredMemoRecord:
        """Persist an updated memo artifact."""

        return self.storage.save_memo(memo)
