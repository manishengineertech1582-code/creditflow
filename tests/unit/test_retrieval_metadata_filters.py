"""Unit tests for retrieval metadata filtering."""

from __future__ import annotations

from datetime import date

from backend.common.enums import DocumentType
from backend.retrieval import RetrievalMetadataFilter, RetrievalQuery


def test_retrieval_service_filters_by_document_type(retrieval_service) -> None:
    response = retrieval_service.retrieve(
        RetrievalQuery(
            request_id="req_retrieval_filter_type_001",
            deal_id="deal_unit_001",
            query="margin pressure",
            top_k=5,
            metadata_filter=RetrievalMetadataFilter(document_types=[DocumentType.MARKET_REPORT]),
        )
    )

    assert {result.citation.document_id for result in response.results} == {"doc_market_001"}


def test_retrieval_service_filters_by_company_and_filing_date(retrieval_service) -> None:
    response = retrieval_service.retrieve(
        RetrievalQuery(
            request_id="req_retrieval_filter_date_001",
            deal_id="deal_unit_001",
            query="financial covenant",
            top_k=5,
            metadata_filter=RetrievalMetadataFilter(
                company_names=["Acme Corp"],
                filing_date_from=date(2026, 3, 25),
            ),
        )
    )

    assert {result.citation.document_id for result in response.results} == {"doc_001"}
