"""Integration tests for persistent analyst actions using durable storage."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.common.enums import StorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.config import load_application_config


def test_analyst_actions_persist_across_app_instances(
    deal_intake_api_payload: dict[str, object],
    auth_headers: dict[str, str],
) -> None:
    workspace_root = Path("data") / "test_pilot_persistence" / new_prefixed_id("pilot")
    database_path = workspace_root / "creditflow_pilot.sqlite"
    uploads_directory = workspace_root / "uploads"
    base_config = load_application_config()
    configured = base_config.model_copy(
        update={
            "storage": base_config.storage.model_copy(
                update={
                    "development_backend": StorageBackendKind.SQLITE,
                    "sqlite_database_path": str(database_path),
                    "uploads_directory": str(uploads_directory),
                },
                deep=True,
            )
        },
        deep=True,
    )

    app_one = create_app(configured)
    with TestClient(app_one) as client_one:
        deal_response = client_one.post("/api/v1/deals", json=deal_intake_api_payload)
        run_response = client_one.post("/api/v1/underwriting/runs", json={"deal_id": deal_response.json()["deal_id"]})
        memo_id = run_response.json()["memo_id"]
        action_response = client_one.post(
            f"/api/v1/memos/{memo_id}/analyst-actions",
            headers=auth_headers,
            json={
                "decision": "EDIT",
                "subject_type": "MEMO_SECTION",
                "subject_id": "financial_analysis_section",
                "rationale": "Tighten wording before pilot circulation.",
                "edited_payload": {"summary": "Edited summary for pilot memo review."},
            },
        )
        assert action_response.status_code == 201

    app_two = create_app(configured)
    with TestClient(app_two) as client_two:
        memo_response = client_two.get(f"/api/v1/memos/{memo_id}")
        list_response = client_two.get(f"/api/v1/memos/{memo_id}/analyst-actions", headers=auth_headers)

    assert memo_response.status_code == 200
    assert list_response.status_code == 200
    memo_actions = memo_response.json()["analyst_actions"]
    list_actions = list_response.json()
    assert len(memo_actions) == 1
    assert len(list_actions) == 1
    assert memo_actions[0]["decision"] == "EDIT"
    assert memo_actions[0]["edited_payload"]["summary"] == "Edited summary for pilot memo review."
    assert list_actions[0]["actor_id"] == "analyst_001"
