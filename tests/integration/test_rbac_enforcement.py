"""Integration tests for RBAC and tenant-override enforcement."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.config import load_application_config


def test_rbac_enforces_viewer_restrictions_and_admin_tenant_override(
    deal_intake_api_payload: dict[str, object],
    admin_headers: dict[str, str],
    tenant_alpha_headers: dict[str, str],
    viewer_headers: dict[str, str],
) -> None:
    with TestClient(create_app(load_application_config())) as client:
        alpha_deal_response = client.post("/api/v1/deals", headers=tenant_alpha_headers, json=deal_intake_api_payload)
        alpha_run_response = client.post(
            "/api/v1/underwriting/runs",
            headers=tenant_alpha_headers,
            json={"deal_id": alpha_deal_response.json()["deal_id"]},
        )
        memo_id = alpha_run_response.json()["memo_id"]

        viewer_cross_tenant_response = client.get(
            f"/api/v1/memos/{memo_id}",
            headers={**viewer_headers, "X-CreditFlow-Tenant-ID": "tenant_alpha"},
        )
        assert viewer_cross_tenant_response.status_code == 403

        viewer_action_response = client.post(
            f"/api/v1/memos/{memo_id}/analyst-actions",
            headers={**viewer_headers, "X-CreditFlow-Tenant-ID": "tenant_alpha"},
            json={"decision": "ACCEPT", "subject_type": "MEMO"},
        )
        assert viewer_action_response.status_code == 403

        admin_cross_tenant_response = client.get(
            f"/api/v1/memos/{memo_id}",
            headers={**admin_headers, "X-CreditFlow-Tenant-ID": "tenant_alpha"},
        )
        assert admin_cross_tenant_response.status_code == 200
