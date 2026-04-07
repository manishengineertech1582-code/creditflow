"""Smoke checks for Phase 7 pilot-readiness behavior."""

from __future__ import annotations

from pathlib import Path


def test_pilot_readiness_flow_and_artifacts(client, auth_headers: dict[str, str]) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    required_paths = [
        "backend/services/analyst_action_service.py",
        "backend/api/routers/analyst_actions.py",
        "backend/api/auth/dependencies.py",
        "backend/storage/sqlite_adapter.py",
        "backend/ingestion/upload_store.py",
        "backend/retrieval/provider_adapter.py",
    ]
    for relative_path in required_paths:
        assert (repo_root / relative_path).exists(), relative_path

    deal_response = client.post(
        "/api/v1/deals",
        json={
            "borrower_id": "borrower_smoke_pilot",
            "deal_name": "Pilot Smoke Deal",
            "source_documents": [],
            "extensions": {
                "sector": "Commercial Services",
                "geography": "US",
                "reporting_period": "LTM",
                "measurement_date": "2026-03-28",
                "currency": "USD",
            },
        },
    )
    deal_id = deal_response.json()["deal_id"]

    upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={"document_type": "credit_agreement", "document_version": "v1"},
        files={
            "document_file": (
                "credit_agreement.txt",
                (
                    b"Revenue 180 EBITDA 55 Total Debt 165 Interest Expense 9 "
                    b"Scheduled Principal 9 Liquidity 28 Maximum Leverage 4.50 Minimum DSCR 1.20"
                ),
                "text/plain",
            )
        },
    )
    assert upload_response.status_code == 201

    market_upload_response = client.post(
        f"/api/v1/deals/{deal_id}/documents/uploads",
        headers=auth_headers,
        data={"document_type": "market_report", "document_version": "v1"},
        files={
            "document_file": (
                "market_report.txt",
                b"Commercial Services sector outlook remains stable with healthy demand and moderate margin pressure.",
                "text/plain",
            )
        },
    )
    assert market_upload_response.status_code == 201

    run_response = client.post("/api/v1/underwriting/runs", json={"deal_id": deal_id})
    assert run_response.status_code == 201
    memo_id = run_response.json()["memo_id"]

    action_response = client.post(
        f"/api/v1/memos/{memo_id}/analyst-actions",
        headers=auth_headers,
        json={"decision": "ACCEPT", "subject_type": "MEMO", "rationale": "Pilot ready."},
    )
    assert action_response.status_code == 201

    memo_response = client.get(f"/api/v1/memos/{memo_id}")
    assert memo_response.status_code == 200
    body = memo_response.json()
    assert body["analyst_actions"]
    assert body["analyst_actions"][0]["decision"] == "ACCEPT"
