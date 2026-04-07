"""Authentication dependencies for protected FastAPI routes."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import HTTPException, Request, status

from backend.api.auth.rbac import assert_actor_roles, resolve_effective_tenant_id
from backend.api.dependencies.container import get_container
from backend.common.auth import AuthenticatedActor
from backend.common.enums import ActorRole, AuthMode
from backend.common.exceptions import AuthenticationError, AuthorizationError


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def resolve_optional_authenticated_actor(request: Request) -> AuthenticatedActor | None:
    """Resolve an actor from the current request when credentials are present."""

    container = get_container(request)
    auth_config = container.config.auth
    if not auth_config.enabled or auth_config.mode == AuthMode.DISABLED:
        return AuthenticatedActor(
            actor_id="system_local",
            display_name="Local Development Actor",
            roles=[ActorRole.ADMIN, ActorRole.ANALYST, ActorRole.SYSTEM],
            auth_mode=AuthMode.DISABLED,
        )

    raw_header = request.headers.get(auth_config.header_name)
    if raw_header is None or not raw_header.strip():
        return None
    scheme, _, token = raw_header.partition(" ")
    if scheme != auth_config.scheme or not token.strip():
        raise _unauthorized("Invalid authorization header format.")
    try:
        return container.session_manager.authenticate_token(token.strip())
    except AuthenticationError as exc:
        raise _unauthorized(str(exc)) from exc


def resolve_request_tenant_scope(
    request: Request,
    actor: AuthenticatedActor | None,
) -> tuple[str, bool]:
    """Resolve the effective tenant identifier and whether it was admin-overridden."""

    container = get_container(request)
    requested_tenant_id = request.headers.get(container.config.auth.tenant_header_name)
    try:
        return resolve_effective_tenant_id(actor, requested_tenant_id)
    except AuthorizationError as exc:
        raise _forbidden(str(exc)) from exc


def require_authenticated_actor(request: Request) -> AuthenticatedActor:
    """Resolve an authenticated actor for protected runtime operations."""

    actor = getattr(request.state, "authenticated_actor", None)
    if actor is None:
        actor = resolve_optional_authenticated_actor(request)
    if actor is None:
        raise _unauthorized("Missing authorization header.")
    return actor


def require_roles(*required_roles: ActorRole) -> Callable[[Request], AuthenticatedActor]:
    """Build a dependency that enforces role-based access for protected routes."""

    def dependency(request: Request) -> AuthenticatedActor:
        actor = require_authenticated_actor(request)
        try:
            assert_actor_roles(actor, *required_roles)
        except AuthorizationError as exc:
            raise _forbidden(str(exc)) from exc
        return actor

    return dependency
