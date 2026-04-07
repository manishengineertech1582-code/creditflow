"""Unit tests for retrieval citation formatting helpers."""

from __future__ import annotations

from backend.retrieval import RetrievalQuery


def test_retrieval_service_formats_memo_citation(retrieval_service) -> None:
    response = retrieval_service.retrieve(
        RetrievalQuery(
            request_id="req_citation_001",
            deal_id="deal_unit_001",
            borrower_id="borrower_unit_001",
            query="financial snapshot revenue ebitda",
            top_k=1,
        )
    )

    citation = retrieval_service.format_memo_citation(response.results[0])

    assert citation.citation_id.startswith("cite::")
    assert citation.document_id == "doc_001"
    assert citation.page_number == 3
    assert citation.excerpt
