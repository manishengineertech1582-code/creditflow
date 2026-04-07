"""Integration tests for multi-tenant data isolation across runtime flows."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.common.enums import RetrievalBackendKind, StorageBackendKind, UploadStorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.config import load_application_config


def test_multi_tenant_isolation_across_deals_runs_and_memos(
    deal_intake_api_payload: dict[str, object],
    tenant_alpha_headers: dict[str, str],
    tenant_beta_headers: dict[str, str],
) -> None:
    workspace_root = Path("data") / "test_phase8_multi_tenant" / new_prefixed_id("mt")
    workspace_root.mkdir(parents=True, exist_ok=True)
    base_config = load_application_config()
    configured = base_config.model_copy(
        update={
            "storage": base_config.storage.model_copy(
                update={
                    "development_backend": StorageBackendKind.POSTGRES_COMPATIBLE,
                    "database_url": f"sqlite:///{(workspace_root / 'creditflow_multi_tenant.db').as_posix()}",
                    "upload_backend_kind": UploadStorageBackendKind.PROVIDER_BOUNDARY,
                    "object_storage_provider_name": "memory",
                },
                deep=True,
            ),
            "retrieval": base_config.retrieval.model_copy(
                update={"backend_kind": RetrievalBackendKind.VECTOR_PROVIDER, "provider_name": "memory"},
                deep=True,
            ),
        },
        deep=True,
    )

    with TestClient(create_app(configured)) as client:
        alpha_deal = client.post("/api/v1/deals", headers=tenant_alpha_headers, json=deal_intake_api_payload).json()
        beta_payload = {
            **deal_intake_api_payload,
            "borrower_id": "borrower_beta_001",
            "deal_name": "Beta Isolation Deal",
        }
        beta_deal = client.post("/api/v1/deals", headers=tenant_beta_headers, json=beta_payload).json()

        alpha_run = client.post(
            "/api/v1/underwriting/runs",
            headers=tenant_alpha_headers,
            json={"deal_id": alpha_deal["deal_id"]},
        )
        beta_run = client.post(
            "/api/v1/underwriting/runs",
            headers=tenant_beta_headers,
            json={"deal_id": beta_deal["deal_id"]},
        )

        assert alpha_run.status_code == 201
        assert beta_run.status_code == 201
        alpha_memo_id = alpha_run.json()["memo_id"]
        beta_memo_id = beta_run.json()["memo_id"]

        assert client.get(f"/api/v1/memos/{alpha_memo_id}", headers=tenant_alpha_headers).status_code == 200
        assert client.get(f"/api/v1/memos/{beta_memo_id}", headers=tenant_beta_headers).status_code == 200
        assert client.get(f"/api/v1/memos/{alpha_memo_id}", headers=tenant_beta_headers).status_code == 404
        assert client.get(f"/api/v1/memos/{beta_memo_id}", headers=tenant_alpha_headers).status_code == 404
