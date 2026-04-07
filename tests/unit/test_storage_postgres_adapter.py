"""Unit tests for the Postgres-compatible relational storage adapter."""

from __future__ import annotations

from pathlib import Path

from backend.common.enums import DealLifecycleStatus
from backend.common.ids import new_prefixed_id
from backend.common.tenancy import tenant_scope
from backend.common.time import utc_now
from backend.storage.postgres_adapter import PostgresCompatibleStorageAdapter
from backend.storage.models import StoredDealRecord


def test_postgres_compatible_storage_adapter_enforces_tenant_isolation() -> None:
    workspace_root = Path("data") / "test_phase8_storage" / new_prefixed_id("relational")
    workspace_root.mkdir(parents=True, exist_ok=True)
    database_url = f"sqlite:///{(workspace_root / 'creditflow_relational.db').as_posix()}"
    adapter = PostgresCompatibleStorageAdapter(database_url)

    with tenant_scope(tenant_id="tenant_alpha"):
        stored_alpha = adapter.save_deal(
            StoredDealRecord(
                deal_id="deal_shared_001",
                borrower_id="borrower_alpha_001",
                deal_name="Alpha Deal",
                status=DealLifecycleStatus.RECEIVED,
                received_at=utc_now(),
                updated_at=utc_now(),
            )
        )
        assert adapter.get_deal("deal_shared_001") is not None
        assert stored_alpha.tenant_id == "tenant_alpha"

    with tenant_scope(tenant_id="tenant_beta"):
        assert adapter.get_deal("deal_shared_001") is None
        stored_beta = adapter.save_deal(
            StoredDealRecord(
                deal_id="deal_shared_001",
                borrower_id="borrower_beta_001",
                deal_name="Beta Deal",
                status=DealLifecycleStatus.RECEIVED,
                received_at=utc_now(),
                updated_at=utc_now(),
            )
        )
        assert stored_beta.tenant_id == "tenant_beta"
        assert len(adapter.list_deals()) == 1

    with tenant_scope(tenant_id="tenant_alpha"):
        assert adapter.get_deal("deal_shared_001") is not None
        assert len(adapter.list_deals()) == 1
