"""Unit tests for the durable SQLite storage adapter."""

from __future__ import annotations

from pathlib import Path

from backend.common.enums import DealLifecycleStatus, StorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.schemas.common import SourceDocumentRef
from backend.storage import SQLiteStorageAdapter, StoredDealRecord


def test_sqlite_storage_adapter_persists_deals_across_instances() -> None:
    database_path = Path("data") / "test_sqlite" / f"{new_prefixed_id('sqlite')}.db"
    adapter = SQLiteStorageAdapter(database_path)
    stored = adapter.save_deal(
        StoredDealRecord(
            deal_id="deal_sqlite_001",
            borrower_id="borrower_sqlite_001",
            deal_name="SQLite Pilot Deal",
            status=DealLifecycleStatus.RECEIVED,
            source_documents=[
                SourceDocumentRef(
                    document_id="doc_sqlite_001",
                    document_type="credit_agreement",
                    document_version="v1",
                    file_name="credit_agreement.txt",
                    page_refs=[1],
                    extensions={},
                )
            ],
        )
    )

    reloaded_adapter = SQLiteStorageAdapter(database_path)
    reloaded = reloaded_adapter.get_deal("deal_sqlite_001")

    assert stored.deal_id == "deal_sqlite_001"
    assert reloaded is not None
    assert reloaded.deal_name == "SQLite Pilot Deal"
    assert reloaded_adapter.backend_name == StorageBackendKind.SQLITE
    assert reloaded_adapter.healthcheck()["status"] == "available"
