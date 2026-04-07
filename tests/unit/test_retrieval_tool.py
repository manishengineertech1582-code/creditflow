"""Unit tests for the deterministic retrieval tool."""

from __future__ import annotations

from agents.tools.base.contracts import RetrievalToolInput


def test_retrieval_tool_returns_ranked_results(retrieval_tool) -> None:
    output = retrieval_tool.execute(
        RetrievalToolInput(
            request_id="req_retrieval_001",
            query="credit agreement covenant leverage",
            top_k=2,
        )
    )

    assert output.query == "credit agreement covenant leverage"
    assert len(output.results) == 1
    assert output.results[0].document_id == "doc_001"
    assert output.results[0].citation_id.startswith("cite::")


def test_retrieval_tool_respects_document_filters(retrieval_tool) -> None:
    output = retrieval_tool.execute(
        RetrievalToolInput(
            request_id="req_retrieval_002",
            query="market demand margin",
            top_k=3,
            document_filters=["doc_market_001"],
        )
    )

    assert output.query == "market demand margin"
    assert [result.document_id for result in output.results] == ["doc_market_001"]
