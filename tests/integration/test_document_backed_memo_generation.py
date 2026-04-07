"""Integration tests for document-backed memo generation."""

from __future__ import annotations


def _payload_for_document_backed_memo() -> dict[str, object]:
    return {
        "borrower_id": "borrower_api_docs_002",
        "deal_name": "Northwind Document Backed Credit",
        "submitted_by": "integration-test",
        "extensions": {
            "sector": "Commercial Services",
            "geography": "US",
            "reporting_period": "LTM",
            "measurement_date": "2026-03-27",
            "currency": "USD",
        },
        "source_documents": [
            {
                "document_id": "doc_credit_api_002",
                "document_type": "credit_agreement",
                "document_version": "v1",
                "file_name": "credit_agreement.pdf",
                "page_refs": [4],
                "extensions": {
                    "company_name": "Northwind LLC",
                    "filing_date": "2026-03-27",
                    "sections": [
                        {
                            "title": "Financial Snapshot",
                            "text": "Revenue 220.0 EBITDA 68.75 Total Debt 220.0 Interest Expense 11.0 Scheduled Principal 10.0 Liquidity 32.0",
                            "page_refs": [4],
                        },
                        {
                            "title": "Covenant Grid",
                            "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                            "page_refs": [5],
                        },
                    ],
                },
            },
            {
                "document_id": "doc_market_api_002",
                "document_type": "market_report",
                "document_version": "v1",
                "file_name": "market_report.pdf",
                "page_refs": [7],
                "extensions": {
                    "company_name": "Northwind LLC",
                    "filing_date": "2026-03-21",
                    "sections": [
                        {
                            "title": "Market Outlook",
                            "text": "Demand remains stable although margin pressure is elevated across peers.",
                            "page_refs": [7],
                        }
                    ],
                },
            },
        ],
    }


def test_document_backed_memo_contains_ingested_document_citations(client) -> None:
    deal_response = client.post("/api/v1/deals", json=_payload_for_document_backed_memo())
    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    memo_id = run_response.json()["memo_id"]

    response = client.get(f"/api/v1/memos/{memo_id}")

    assert response.status_code == 200
    payload = response.json()["payload"]
    assert payload["citations"]
    assert all(citation["citation_id"].startswith("cite::") for citation in payload["citations"])
    assert payload["financial_analysis_section"]["citations"][0]["excerpt"]
    assert payload["financial_analysis_section"]["attributed_values"]
    assert payload["financial_analysis_section"]["attributed_values"][0]["citations"][0]["excerpt"]
    assert payload["covenant_section"]["citations"][0]["document_id"] == "doc_credit_api_002"
    assert payload["covenant_section"]["retrieval_diagnostics"][0]["hit_count"] >= 1
    assert payload["covenant_section"]["attributed_values"]
    assert payload["covenant_section"]["attributed_values"][0]["citations"][0]["page_number"] >= 1
    assert payload["industry_risk_section"]["retrieval_diagnostics"][0]["query"].startswith("Commercial Services")
