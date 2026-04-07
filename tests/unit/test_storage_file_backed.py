"""Unit tests for the file-backed development storage adapter."""

from __future__ import annotations

from pathlib import Path

from backend.common.enums import DealLifecycleStatus
from backend.common.ids import new_prefixed_id
from backend.schemas.common import SourceDocumentRef
from backend.storage.file_backed import FileBackedStorageAdapter
from backend.storage.models import StoredDealRecord


def test_file_backed_storage_round_trips_deal() -> None:
    storage = FileBackedStorageAdapter(Path("data") / "test_file_backed" / new_prefixed_id("storage"))
    deal = StoredDealRecord(
        deal_id="deal_file_001",
        borrower_id="borrower_file_001",
        deal_name="File Backed Deal",
        status=DealLifecycleStatus.READY_FOR_UNDERWRITING,
        source_documents=[
            SourceDocumentRef(
                document_id="doc_file_001",
                document_type="credit_agreement",
                document_version="v1",
                file_name="credit_agreement.pdf",
                section_refs=["financial_snapshot"],
                page_refs=[2],
            )
        ],
        registered_document_ids=["doc_file_001"],
    )

    stored = storage.save_deal(deal)

    assert storage.healthcheck()["backend"] == "file_backed"
    assert storage.get_deal(stored.deal_id) == stored
