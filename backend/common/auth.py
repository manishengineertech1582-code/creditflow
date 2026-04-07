"""Shared authentication context and models used across API and service layers."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Iterator

from pydantic import Field

from backend.common.constants import DEFAULT_TENANT_ID
from backend.common.enums import ActorRole, AuthMode
from backend.schemas.common import StrictModel

_ACTOR_CONTEXT: ContextVar["AuthenticatedActor | None"] = ContextVar("creditflow_actor", default=None)


class AuthenticatedActor(StrictModel):
    """Authenticated actor resolved from the auth boundary."""

    actor_id: str = Field(..., description="Stable actor identifier.")
    display_name: str = Field(..., description="Human-readable actor name.")
    roles: list[ActorRole] = Field(default_factory=list, description="Roles granted to the actor.")
    tenant_id: str = Field(default=DEFAULT_TENANT_ID, description="Tenant identifier bound to the actor.")
    session_id: str | None = Field(default=None, description="Session identifier when the actor is session-backed.")
    auth_mode: AuthMode = Field(default=AuthMode.DISABLED, description="Auth mode used to resolve the actor.")


@dataclass(slots=True)
class ActorContextTokens:
    """Context tokens required to safely reset actor state."""

    actor: Token[AuthenticatedActor | None]


def get_authenticated_actor() -> AuthenticatedActor | None:
    """Return the actor currently bound to the active execution context."""

    return _ACTOR_CONTEXT.get()


def bind_authenticated_actor(actor: AuthenticatedActor | None) -> ActorContextTokens:
    """Bind an authenticated actor into the current execution context."""

    return ActorContextTokens(actor=_ACTOR_CONTEXT.set(actor.model_copy(deep=True) if actor is not None else None))


def reset_authenticated_actor(tokens: ActorContextTokens) -> None:
    """Reset the previously bound actor context."""

    _ACTOR_CONTEXT.reset(tokens.actor)


@contextmanager
def authenticated_actor_scope(actor: AuthenticatedActor | None) -> Iterator[AuthenticatedActor | None]:
    """Temporarily bind an authenticated actor for the current scope."""

    tokens = bind_authenticated_actor(actor)
    try:
        yield actor
    finally:
        reset_authenticated_actor(tokens)
