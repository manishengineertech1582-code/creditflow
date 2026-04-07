"""Unit tests for the local retrieval service."""

from __future__ import annotations

from backend.retrieval import RetrievalMetadataFilter, RetrievalQuery


def test_retrieval_service_returns_citation_ready_results(retrieval_service) -> None:
    response = retrieval_service.retrieve(
        RetrievalQuery(
            request_id="req_retrieval_service_001",
            deal_id="deal_unit_001",
            borrower_id="borrower_unit_001",
            query="market demand margin pressure",
            top_k=2,
        )
    )

    assert len(response.results) == 2
    assert response.results[0].citation.citation_id.startswith("cite::")
    assert response.results[0].citation.document_id == "doc_market_001"
    assert response.results[0].matched_terms


def test_retrieval_service_healthcheck_exposes_local_backend(retrieval_service) -> None:
    assert retrieval_service.healthcheck()["backend"] == "local_retrieval_adapter"
