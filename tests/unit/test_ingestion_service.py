"""Unit tests for document ingestion and normalization."""

from __future__ import annotations

import pytest

from backend.common.exceptions import ConflictError
from backend.ingestion import DocumentRegistrationRequest


def test_ingestion_service_registers_normalized_documents(
    document_ingestion_service,
    source_documents,
    document_repository,
) -> None:
    result = document_ingestion_service.register_documents(
        DocumentRegistrationRequest(
            deal_id="deal_ingestion_001",
            borrower_id="borrower_ingestion_001",
            source_documents=source_documents,
        )
    )

    assert result.registered_document_ids == ["doc_001", "doc_market_001"]
    assert len(result.normalized_source_documents[0].section_refs) == 3
    stored_document = document_repository.get("doc_001")
    assert stored_document is not None
    assert stored_document.company_name == "Acme Corp"
    assert stored_document.sections[0].citation.citation_id.startswith("cite::doc_001")
    assert stored_document.sections[0].source_document == "doc_001"
    assert stored_document.sections[0].page_number == 3
    assert stored_document.sections[0].document_type.value == "credit_agreement"
    assert stored_document.sections[0].ocr_used is False


def test_ingestion_service_rejects_duplicate_document_registration(
    document_ingestion_service,
    source_documents,
) -> None:
    request = DocumentRegistrationRequest(
        deal_id="deal_ingestion_002",
        borrower_id="borrower_ingestion_002",
        source_documents=source_documents,
    )
    document_ingestion_service.register_documents(request)

    with pytest.raises(ConflictError):
        document_ingestion_service.register_documents(request)
