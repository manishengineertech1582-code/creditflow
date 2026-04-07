"""Repository wrapper for persisted analyst actions."""

from __future__ import annotations

from dataclasses import dataclass

from backend.storage.base import StorageAdapter
from backend.storage.models import StoredAnalystActionRecord


@dataclass(slots=True)
class AnalystActionRepository:
    """Encapsulate analyst-action persistence and retrieval."""

    storage: StorageAdapter

    def save(self, action: StoredAnalystActionRecord) -> StoredAnalystActionRecord:
        """Persist a structured analyst action record."""

        return self.storage.save_analyst_action(action)

    def get(self, action_id: str) -> StoredAnalystActionRecord | None:
        """Fetch a single analyst action by identifier."""

        return self.storage.get_analyst_action(action_id)

    def list_for_memo(self, memo_id: str) -> list[StoredAnalystActionRecord]:
        """Return analyst actions scoped to a memo."""

        return self.storage.list_analyst_actions(memo_id=memo_id)
