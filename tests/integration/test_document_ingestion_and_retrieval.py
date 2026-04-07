"""Integration tests for document ingestion plus local retrieval."""

from __future__ import annotations

from backend.common.enums import DocumentType
from backend.ingestion import DocumentIngestionService, DocumentRegistrationRequest, LocalDocumentNormalizationPipeline
from backend.retrieval import LocalRetrievalAdapter, RetrievalMetadataFilter, RetrievalQuery, RetrievalService
from backend.schemas.common import SourceDocumentRef
from backend.storage import DocumentRepository, InMemoryStorageAdapter


def test_document_ingestion_and_retrieval_work_together() -> None:
    storage = InMemoryStorageAdapter()
    document_repository = DocumentRepository(storage=storage)
    ingestion_service = DocumentIngestionService(
        pipeline=LocalDocumentNormalizationPipeline(),
        document_repository=document_repository,
    )
    retrieval_service = RetrievalService(adapter=LocalRetrievalAdapter(document_repository=document_repository))
    ingestion_service.register_documents(
        DocumentRegistrationRequest(
            deal_id="deal_docs_001",
            borrower_id="borrower_docs_001",
            source_documents=[
                SourceDocumentRef(
                    document_id="doc_docs_credit_001",
                    document_type=DocumentType.CREDIT_AGREEMENT,
                    document_version="v1",
                    file_name="credit_agreement.pdf",
                    page_refs=[4],
                    extensions={
                        "company_name": "Northwind LLC",
                        "filing_date": "2026-03-27",
                        "sections": [
                            {
                                "title": "Covenant Grid",
                                "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                                "page_refs": [4],
                            }
                        ],
                    },
                ),
                SourceDocumentRef(
                    document_id="doc_docs_market_001",
                    document_type=DocumentType.MARKET_REPORT,
                    document_version="v1",
                    file_name="market_report.pdf",
                    page_refs=[8],
                    extensions={
                        "company_name": "Northwind LLC",
                        "filing_date": "2026-03-20",
                        "sections": [
                            {
                                "title": "Market Outlook",
                                "text": "Demand remains resilient while margin pressure persists across the sector.",
                                "page_refs": [8],
                            }
                        ],
                    },
                ),
            ],
        )
    )

    response = retrieval_service.retrieve(
        RetrievalQuery(
            request_id="req_docs_retrieval_001",
            deal_id="deal_docs_001",
            borrower_id="borrower_docs_001",
            query="margin pressure sector",
            top_k=3,
            metadata_filter=RetrievalMetadataFilter(document_types=[DocumentType.MARKET_REPORT]),
        )
    )

    assert response.results
    assert response.results[0].citation.document_id == "doc_docs_market_001"
    assert response.results[0].citation.citation_id.startswith("cite::doc_docs_market_001")
