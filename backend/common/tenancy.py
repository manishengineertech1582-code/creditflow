"""Tenant-context helpers used across multi-tenant runtime flows."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Iterator

from backend.common.constants import DEFAULT_TENANT_ID

_TENANT_ID_CONTEXT: ContextVar[str] = ContextVar("creditflow_tenant_id", default=DEFAULT_TENANT_ID)
_TENANT_OVERRIDE_CONTEXT: ContextVar[bool] = ContextVar("creditflow_tenant_override", default=False)


@dataclass(slots=True)
class TenantContext:
    """Resolved tenant metadata bound to the current execution context."""

    tenant_id: str = DEFAULT_TENANT_ID
    admin_override: bool = False


@dataclass(slots=True)
class TenantContextTokens:
    """Context tokens required to reset tenant context safely."""

    tenant_id: Token[str]
    admin_override: Token[bool]


def get_tenant_context() -> TenantContext:
    """Return the currently bound tenant context."""

    return TenantContext(
        tenant_id=_TENANT_ID_CONTEXT.get(),
        admin_override=_TENANT_OVERRIDE_CONTEXT.get(),
    )


def get_current_tenant_id() -> str:
    """Return the currently bound tenant identifier."""

    return get_tenant_context().tenant_id


def bind_tenant_context(context: TenantContext) -> TenantContextTokens:
    """Bind tenant context into the current execution scope."""

    return TenantContextTokens(
        tenant_id=_TENANT_ID_CONTEXT.set(context.tenant_id),
        admin_override=_TENANT_OVERRIDE_CONTEXT.set(context.admin_override),
    )


def reset_tenant_context(tokens: TenantContextTokens) -> None:
    """Reset tenant context to the previously bound state."""

    _TENANT_ID_CONTEXT.reset(tokens.tenant_id)
    _TENANT_OVERRIDE_CONTEXT.reset(tokens.admin_override)


@contextmanager
def tenant_scope(*, tenant_id: str, admin_override: bool = False) -> Iterator[TenantContext]:
    """Temporarily bind tenant context for a request or service scope."""

    resolved = TenantContext(tenant_id=tenant_id or DEFAULT_TENANT_ID, admin_override=admin_override)
    tokens = bind_tenant_context(resolved)
    try:
        yield resolved
    finally:
        reset_tenant_context(tokens)
