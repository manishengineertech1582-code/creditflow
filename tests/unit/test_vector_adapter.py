"""Unit tests for the scalable retrieval provider boundary."""

from __future__ import annotations

from backend.common.enums import DocumentLifecycleStatus, DocumentType
from backend.common.tenancy import tenant_scope
from backend.retrieval import InMemoryVectorSearchProvider, ProviderVectorRetrievalAdapter, RetrievalQuery
from backend.schemas.common import SourceDocumentRef
from backend.storage import (
    DocumentRepository,
    InMemoryStorageAdapter,
    StoredArtifactCitation,
    StoredDocumentRecord,
    StoredDocumentSection,
)


def test_vector_retrieval_adapter_returns_provider_enriched_results() -> None:
    storage = InMemoryStorageAdapter()
    repository = DocumentRepository(storage=storage)
    with tenant_scope(tenant_id="tenant_alpha"):
        repository.save(
            StoredDocumentRecord(
                document_id="doc_vector_001",
                deal_id="deal_vector_001",
                borrower_id="borrower_vector_001",
                status=DocumentLifecycleStatus.NORMALIZED,
                document_type=DocumentType.CREDIT_AGREEMENT,
                document_version="v1",
                file_name="credit_agreement.txt",
                parser_strategy="local_text",
                source_ref=SourceDocumentRef(
                    document_id="doc_vector_001",
                    document_type=DocumentType.CREDIT_AGREEMENT,
                    document_version="v1",
                    file_name="credit_agreement.txt",
                    section_refs=[],
                    page_refs=[],
                    extensions={},
                ),
                raw_text="Revenue 100 EBITDA 25",
                sections=[
                    StoredDocumentSection(
                        section_id="financial_snapshot",
                        title="Financial Snapshot",
                        text="Revenue 100 EBITDA 25",
                        page_refs=[1],
                        section_type="financial_snapshot",
                        citation=StoredArtifactCitation(
                            citation_id="cite::doc_vector_001::financial_snapshot",
                            document_id="doc_vector_001",
                            document_type=DocumentType.CREDIT_AGREEMENT,
                            file_name="credit_agreement.txt",
                            section_id="financial_snapshot",
                            page_number=1,
                            excerpt="Revenue 100 EBITDA 25",
                            extraction_method="provided_section_payload",
                            confidence=1.0,
                        ),
                        source_file="credit_agreement.txt",
                        extraction_method="provided_section_payload",
                        confidence=1.0,
                    )
                ],
            )
        )
        adapter = ProviderVectorRetrievalAdapter(provider=InMemoryVectorSearchProvider(document_repository=repository))
        response = adapter.retrieve(
            RetrievalQuery(
                request_id="req_vector_001",
                deal_id="deal_vector_001",
                borrower_id="borrower_vector_001",
                query="Revenue EBITDA",
                top_k=5,
            )
        )

    assert response.request_id == "req_vector_001"
    assert response.deal_id == "deal_vector_001"
    assert response.results
    assert response.results[0].metadata["provider_name"] == "memory_vector_provider"
