"""Integration tests for concurrent underwriting execution safety."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from backend.api.app import create_app
from backend.common.auth import authenticated_actor_scope
from backend.common.enums import StorageBackendKind
from backend.common.ids import new_prefixed_id
from backend.common.tenancy import tenant_scope
from backend.config import load_application_config


def test_concurrent_underwriting_runs_complete_without_storage_corruption(
    deal_intake_api_payload: dict[str, object],
    tenant_alpha_headers: dict[str, str],
) -> None:
    workspace_root = Path("data") / "test_phase8_concurrency" / new_prefixed_id("concurrency")
    workspace_root.mkdir(parents=True, exist_ok=True)
    base_config = load_application_config()
    configured = base_config.model_copy(
        update={
            "storage": base_config.storage.model_copy(
                update={
                    "development_backend": StorageBackendKind.POSTGRES_COMPATIBLE,
                    "database_url": f"sqlite:///{(workspace_root / 'creditflow_concurrency.db').as_posix()}",
                },
                deep=True,
            )
        },
        deep=True,
    )

    app = create_app(configured)
    container = app.state.container
    actor = container.session_manager.authenticate_static_token("tenant-alpha-analyst-token")

    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        deal_response = client.post("/api/v1/deals", headers=tenant_alpha_headers, json=deal_intake_api_payload)
        deal_id = deal_response.json()["deal_id"]

    def execute_run() -> tuple[str, str]:
        with authenticated_actor_scope(actor), tenant_scope(tenant_id=actor.tenant_id):
            result = container.underwriting_service.run_underwriting(deal_id=deal_id, force_rerun=True)
            return result.workflow.workflow_id, result.memo.memo_id

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: execute_run(), range(4)))

    workflow_ids = {workflow_id for workflow_id, _ in results}
    memo_ids = {memo_id for _, memo_id in results}

    assert len(workflow_ids) == 4
    assert len(memo_ids) == 4

    with tenant_scope(tenant_id=actor.tenant_id):
        assert len(container.storage.list_workflows(deal_id=deal_id)) >= 4
        assert len(container.storage.list_memos(deal_id=deal_id)) >= 4
