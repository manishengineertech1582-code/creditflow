"""Integration tests for underwriting runs backed by ingested documents."""

from __future__ import annotations


def _document_backed_payload() -> dict[str, object]:
    return {
        "borrower_id": "borrower_api_docs_001",
        "deal_name": "Acme Document Backed Term Loan",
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
                "document_id": "doc_credit_api_001",
                "document_type": "credit_agreement",
                "document_version": "v1",
                "file_name": "credit_agreement.pdf",
                "page_refs": [4],
                "extensions": {
                    "company_name": "Acme Corp",
                    "filing_date": "2026-03-27",
                    "sections": [
                        {
                            "section_id": "financial_snapshot",
                            "title": "Financial Snapshot",
                            "text": "Revenue 240.0 EBITDA 75.0 Total Debt 240.0 Interest Expense 12.0 Scheduled Principal 10.0 Liquidity 35.0",
                            "page_refs": [4],
                        },
                        {
                            "section_id": "covenant_grid",
                            "title": "Covenant Grid",
                            "text": "Maximum leverage 4.50 Minimum DSCR 1.20",
                            "page_refs": [5],
                        },
                    ],
                },
            },
            {
                "document_id": "doc_market_api_001",
                "document_type": "market_report",
                "document_version": "v1",
                "file_name": "market_report.pdf",
                "page_refs": [9],
                "extensions": {
                    "company_name": "Acme Corp",
                    "filing_date": "2026-03-20",
                    "sections": [
                        {
                            "section_id": "market_outlook",
                            "title": "Market Outlook",
                            "text": "Commercial Services demand remains resilient while margin pressure remains elevated.",
                            "page_refs": [9],
                        }
                    ],
                },
            },
        ],
    }


def test_underwriting_run_uses_ingested_documents_and_returns_citations(client) -> None:
    deal_response = client.post("/api/v1/deals", json=_document_backed_payload())
    deal_id = deal_response.json()["deal_id"]

    response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["memo"]["financial_analysis_section"]["citations"]
    assert body["memo"]["industry_risk_section"]["citations"]
    assert body["memo"]["citations"][0]["citation_id"].startswith("cite::")
    assert {citation["document_id"] for citation in body["memo"]["citations"]} >= {"doc_credit_api_001"}
