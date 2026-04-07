"""Signed-session management for authenticated runtime actors."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import Field

from backend.common.auth import AuthenticatedActor
from backend.common.enums import AuthMode
from backend.common.exceptions import AuthenticationError, ConfigurationError
from backend.common.ids import new_prefixed_id
from backend.common.time import utc_now
from backend.config.models import AuthConfig, StaticTokenConfig
from backend.schemas.common import StrictModel


class SessionTokenClaims(StrictModel):
    """Claims embedded in a signed CreditFlow session token."""

    session_id: str = Field(..., description="Stable session identifier.")
    actor_id: str = Field(..., description="Authenticated actor identifier.")
    display_name: str = Field(..., description="Human-readable actor display name.")
    tenant_id: str = Field(..., description="Tenant identifier bound to the session.")
    roles: list[str] = Field(default_factory=list, description="Granted role values serialized into the token.")
    issued_at: datetime = Field(..., description="UTC timestamp when the session was issued.")
    expires_at: datetime = Field(..., description="UTC timestamp when the session expires.")


@dataclass(slots=True)
class SessionManager:
    """Issue and validate signed session tokens for authenticated actors."""

    auth_config: AuthConfig

    def issue_session(self, actor: AuthenticatedActor, *, ttl_seconds: int | None = None) -> str:
        """Issue a signed session token for the provided actor."""

        self._ensure_session_support()
        now = utc_now()
        claims = SessionTokenClaims(
            session_id=new_prefixed_id("session"),
            actor_id=actor.actor_id,
            display_name=actor.display_name,
            tenant_id=actor.tenant_id,
            roles=[role.value for role in actor.roles],
            issued_at=now,
            expires_at=now + timedelta(seconds=ttl_seconds or self.auth_config.session_ttl_seconds),
        )
        payload_bytes = claims.model_dump_json().encode("utf-8")
        encoded_payload = self._base64url_encode(payload_bytes)
        signature = self._sign(encoded_payload.encode("utf-8"))
        return f"cfsession.{encoded_payload}.{signature}"

    def authenticate_token(self, token: str) -> AuthenticatedActor:
        """Authenticate a bearer token using session or static-token validation."""

        normalized_token = token.strip()
        if not normalized_token:
            raise AuthenticationError("Bearer token is empty.")
        if normalized_token.startswith("cfsession."):
            if self.auth_config.mode not in {AuthMode.SESSION_TOKEN, AuthMode.HYBRID}:
                raise AuthenticationError("Session tokens are not accepted by the current runtime.")
            return self._authenticate_session_token(normalized_token)
        if self.auth_config.mode == AuthMode.SESSION_TOKEN and not self.auth_config.allow_static_token_fallback:
            raise AuthenticationError("Session token required for this runtime.")
        return self._authenticate_static_token(normalized_token)

    def authenticate_static_token(self, token: str) -> AuthenticatedActor:
        """Resolve a bootstrap static token into an authenticated actor."""

        return self._authenticate_static_token(token.strip())

    def _authenticate_session_token(self, token: str) -> AuthenticatedActor:
        self._ensure_session_support()
        parts = token.split(".")
        if len(parts) != 3 or parts[0] != "cfsession":
            raise AuthenticationError("Malformed session token.")
        encoded_payload = parts[1]
        provided_signature = parts[2]
        expected_signature = self._sign(encoded_payload.encode("utf-8"))
        if not hmac.compare_digest(provided_signature, expected_signature):
            raise AuthenticationError("Invalid session token signature.")
        try:
            claims_data = json.loads(self._base64url_decode(encoded_payload).decode("utf-8"))
        except (ValueError, json.JSONDecodeError) as exc:
            raise AuthenticationError("Session token payload is invalid.") from exc
        claims = SessionTokenClaims.model_validate(claims_data)
        if claims.expires_at <= utc_now():
            raise AuthenticationError("Session token has expired.")
        return AuthenticatedActor(
            actor_id=claims.actor_id,
            display_name=claims.display_name,
            roles=[role for role in self._resolve_roles(claims.roles)],
            tenant_id=claims.tenant_id,
            session_id=claims.session_id,
            auth_mode=AuthMode.SESSION_TOKEN,
        )

    def _authenticate_static_token(self, token: str) -> AuthenticatedActor:
        entry = next((candidate for candidate in self.auth_config.static_tokens if candidate.token == token), None)
        if entry is None:
            raise AuthenticationError("Invalid bearer token.")
        return self._actor_from_static_token(entry)

    def _actor_from_static_token(self, entry: StaticTokenConfig) -> AuthenticatedActor:
        return AuthenticatedActor(
            actor_id=entry.actor_id,
            display_name=entry.display_name,
            roles=list(entry.roles),
            tenant_id=entry.tenant_id,
            auth_mode=AuthMode.STATIC_TOKEN,
        )

    def _ensure_session_support(self) -> None:
        if self.auth_config.mode not in {AuthMode.SESSION_TOKEN, AuthMode.HYBRID}:
            raise ConfigurationError("Session management is not enabled for the current auth mode.")
        if not self.auth_config.session_secret:
            raise ConfigurationError("Session auth requires a non-empty session_secret.")

    def _sign(self, payload: bytes) -> str:
        secret = (self.auth_config.session_secret or "").encode("utf-8")
        digest = hmac.new(secret, payload, hashlib.sha256).digest()
        return self._base64url_encode(digest)

    @staticmethod
    def _base64url_encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).decode("utf-8").rstrip("=")

    @staticmethod
    def _base64url_decode(value: str) -> bytes:
        padding = "=" * (-len(value) % 4)
        return base64.urlsafe_b64decode(f"{value}{padding}".encode("utf-8"))

    @staticmethod
    def _resolve_roles(role_values: list[str]) -> list:
        from backend.common.enums import ActorRole

        return [ActorRole(role_value) for role_value in role_values]
