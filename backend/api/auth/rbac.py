"""Role and tenant-scoping helpers for protected runtime operations."""

from __future__ import annotations

from backend.common.auth import AuthenticatedActor
from backend.common.enums import ActorRole
from backend.common.exceptions import AuthorizationError
from backend.common.tenancy import get_current_tenant_id


def actor_has_any_role(actor: AuthenticatedActor, *required_roles: ActorRole) -> bool:
    """Return whether the actor has any of the requested roles."""

    if not required_roles:
        return True
    return not set(required_roles).isdisjoint(set(actor.roles))


def assert_actor_roles(actor: AuthenticatedActor, *required_roles: ActorRole) -> None:
    """Raise when an actor lacks the roles required for an operation."""

    if actor_has_any_role(actor, *required_roles):
        return
    expected_roles = ", ".join(sorted(role.value for role in required_roles))
    raise AuthorizationError(f"Authenticated actor lacks required roles: {expected_roles}.")


def resolve_effective_tenant_id(
    actor: AuthenticatedActor | None,
    requested_tenant_id: str | None = None,
) -> tuple[str, bool]:
    """Resolve the effective tenant identifier for the current request."""

    if actor is None:
        return get_current_tenant_id(), False
    if requested_tenant_id is None or requested_tenant_id == "" or requested_tenant_id == actor.tenant_id:
        return actor.tenant_id, False
    if ActorRole.ADMIN in actor.roles or ActorRole.SYSTEM in actor.roles:
        return requested_tenant_id, True
    raise AuthorizationError(
        f"Authenticated actor '{actor.actor_id}' cannot access tenant '{requested_tenant_id}'."
    )
