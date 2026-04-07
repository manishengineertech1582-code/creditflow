"""Unit tests for signed-session and bootstrap-token auth handling."""

from __future__ import annotations

from backend.api.auth.session_manager import SessionManager
from backend.common.auth import AuthenticatedActor
from backend.common.enums import ActorRole, AuthMode
from backend.config import load_application_config


def test_session_manager_issues_and_validates_session_tokens() -> None:
    config = load_application_config()
    auth_config = config.auth.model_copy(
        update={"mode": AuthMode.HYBRID, "session_secret": "unit-test-session-secret"},
        deep=True,
    )
    manager = SessionManager(auth_config=auth_config)
    actor = AuthenticatedActor(
        actor_id="analyst_unit_001",
        display_name="Unit Analyst",
        roles=[ActorRole.ANALYST],
        tenant_id="tenant_alpha",
        auth_mode=AuthMode.STATIC_TOKEN,
    )

    token = manager.issue_session(actor, ttl_seconds=300)
    resolved_actor = manager.authenticate_token(token)

    assert resolved_actor.actor_id == actor.actor_id
    assert resolved_actor.tenant_id == "tenant_alpha"
    assert resolved_actor.session_id is not None
    assert resolved_actor.auth_mode == AuthMode.SESSION_TOKEN


def test_session_manager_accepts_static_bootstrap_tokens_in_hybrid_mode() -> None:
    config = load_application_config()
    manager = SessionManager(auth_config=config.auth)

    actor = manager.authenticate_token("pilot-analyst-token")

    assert actor.actor_id == "analyst_001"
    assert actor.tenant_id == "tenant_default"
    assert ActorRole.ANALYST in actor.roles
