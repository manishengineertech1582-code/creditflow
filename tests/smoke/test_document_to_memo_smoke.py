"""Smoke test for document-backed memo generation through the API."""

from __future__ import annotations


def test_document_to_memo_smoke_flow(client) -> None:
    payload = {
        "borrower_id": "borrower_smoke_docs_001",
        "deal_name": "Smoke Document Backed Loan",
        "submitted_by": "smoke-test",
        "extensions": {
            "sector": "Commercial Services",
            "geography": "US",
            "reporting_period": "LTM",
            "measurement_date": "2026-03-27",
            "currency": "USD",
        },
        "source_documents": [
            {
                "document_id": "doc_smoke_credit_001",
                "document_type": "credit_agreement",
                "document_version": "v1",
                "file_name": "credit_agreement.pdf",
                "page_refs": [4],
                "extensions": {
                    "company_name": "Smoke Corp",
                    "filing_date": "2026-03-27",
                    "sections": [
                        {
                            "title": "Financial Snapshot",
                            "text": "Revenue 200.0 EBITDA 62.5 Total Debt 200.0 Interest Expense 10.0 Scheduled Principal 10.0 Liquidity 30.0",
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
                "document_id": "doc_smoke_market_001",
                "document_type": "market_report",
                "document_version": "v1",
                "file_name": "market_report.pdf",
                "page_refs": [8],
                "extensions": {
                    "company_name": "Smoke Corp",
                    "filing_date": "2026-03-18",
                    "sections": [
                        {
                            "title": "Market Outlook",
                            "text": "Demand remains resilient but margin pressure persists.",
                            "page_refs": [8],
                        }
                    ],
                },
            },
        ],
    }

    deal_response = client.post("/api/v1/deals", json=payload)
    assert deal_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    assert run_response.status_code == 201
    run_body = run_response.json()
    assert run_body["memo"]["citations"]
    assert run_body["memo"]["financial_analysis_section"]["citations"]

    memo_response = client.get(f"/api/v1/memos/{run_body['memo_id']}")
    assert memo_response.status_code == 200
    memo_body = memo_response.json()
    assert memo_body["payload"]["citations"][0]["citation_id"].startswith("cite::")
    assert memo_body["payload"]["recommendation"].startswith("Proceed to analyst review")
