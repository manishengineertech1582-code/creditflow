"""Smoke checks for Phase 8 production-boundary readiness."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.common.enums import RetrievalBackendKind, StorageBackendKind, UploadStorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.config import load_application_config


def test_production_readiness_smoke_flow(
    tenant_alpha_headers: dict[str, str],
    tenant_beta_headers: dict[str, str],
) -> None:
    workspace_root = Path("data") / "test_phase8_production" / new_prefixed_id("prod")
    workspace_root.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parents[2]
    required_paths = [
        "backend/storage/postgres_adapter.py",
        "backend/api/auth/session_manager.py",
        "backend/api/auth/rbac.py",
        "backend/common/tenancy.py",
        "backend/retrieval/vector_adapter.py",
        "infra/terraform/production_stack.tf",
    ]
    for relative_path in required_paths:
        assert (repo_root / relative_path).exists(), relative_path

    base_config = load_application_config()
    configured = base_config.model_copy(
        update={
            "storage": base_config.storage.model_copy(
                update={
                    "development_backend": StorageBackendKind.POSTGRES_COMPATIBLE,
                    "database_url": f"sqlite:///{(workspace_root / 'creditflow_prod_readiness.db').as_posix()}",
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

    app = create_app(configured)
    with TestClient(app) as client:
        deal_response = client.post(
            "/api/v1/deals",
            headers=tenant_alpha_headers,
            json={
                "borrower_id": "borrower_prod_001",
                "deal_name": "Production Readiness Deal",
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
            headers=tenant_alpha_headers,
            data={"document_type": "credit_agreement", "document_version": "v1"},
            files={
                "document_file": (
                    "credit_agreement.txt",
                    (
                        b"Revenue 240 EBITDA 70 Total Debt 210 Interest Expense 11 "
                        b"Scheduled Principal 11 Liquidity 35 Maximum Leverage 4.50 Minimum DSCR 1.20"
                    ),
                    "text/plain",
                )
            },
        )
        assert upload_response.status_code == 201

        market_upload_response = client.post(
            f"/api/v1/deals/{deal_id}/documents/uploads",
            headers=tenant_alpha_headers,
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

        run_response = client.post(
            "/api/v1/underwriting/runs",
            headers=tenant_alpha_headers,
            json={"deal_id": deal_id, "force_rerun": True},
        )
        assert run_response.status_code == 201
        memo_id = run_response.json()["memo_id"]

        memo_response = client.get(f"/api/v1/memos/{memo_id}", headers=tenant_alpha_headers)
        assert memo_response.status_code == 200
        assert memo_response.json()["payload"]["citations"]

        cross_tenant_response = client.get(f"/api/v1/memos/{memo_id}", headers=tenant_beta_headers)
        assert cross_tenant_response.status_code == 404

        health_response = client.get("/api/v1/health")
        assert health_response.status_code == 200
        assert health_response.json()["dependencies"]["tenancy"] == "enabled"
