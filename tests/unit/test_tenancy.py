"""Unit tests for tenant-context helpers."""

from __future__ import annotations

from backend.common.constants import DEFAULT_TENANT_ID
from backend.common.tenancy import get_current_tenant_id, get_tenant_context, tenant_scope


def test_tenant_scope_binds_and_resets_context() -> None:
    assert get_current_tenant_id() == DEFAULT_TENANT_ID

    with tenant_scope(tenant_id="tenant_alpha", admin_override=True):
        assert get_current_tenant_id() == "tenant_alpha"
        context = get_tenant_context()
        assert context.tenant_id == "tenant_alpha"
        assert context.admin_override is True

    assert get_current_tenant_id() == DEFAULT_TENANT_ID
