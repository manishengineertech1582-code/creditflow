"""Authentication boundary exports for protected runtime routes."""

from backend.api.auth.dependencies import (
    require_authenticated_actor,
    require_roles,
    resolve_optional_authenticated_actor,
    resolve_request_tenant_scope,
)
from backend.api.auth.models import AuthenticatedActor, SessionTokenClaims
from backend.api.auth.session_manager import SessionManager

__all__ = [
    "AuthenticatedActor",
    "SessionManager",
    "SessionTokenClaims",
    "require_authenticated_actor",
    "require_roles",
    "resolve_optional_authenticated_actor",
    "resolve_request_tenant_scope",
]
