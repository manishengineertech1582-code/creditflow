"""Integration tests for protected upload and analyst-action routes."""

from __future__ import annotations


def test_document_upload_route_requires_auth(client) -> None:
    deal_response = client.post(
        "/api/v1/deals",
        json={"borrower_id": "borrower_auth_001", "deal_name": "Auth Deal", "source_documents": []},
    )
    deal_id = deal_response.json()["deal_id"]

    response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        data={"document_type": "credit_agreement", "document_version": "v1"},
        files={"document_file": ("credit_agreement.txt", b"Revenue=100 EBITDA=30 Total Debt=90", "text/plain")},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"


def test_analyst_action_route_requires_auth(client, deal_intake_api_payload: dict[str, object]) -> None:
    deal_response = client.post("/api/v1/deals", json=deal_intake_api_payload)
    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
    memo_id = run_response.json()["memo_id"]

    response = client.post(
        f"/api/v1/memos/{memo_id}/analyst-actions",
        json={"decision": "ACCEPT", "subject_type": "MEMO"},
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"
