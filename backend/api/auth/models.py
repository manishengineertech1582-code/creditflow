"""Typed authentication model re-exports for protected runtime routes."""

from backend.common.auth import AuthenticatedActor
from backend.api.auth.session_manager import SessionTokenClaims

__all__ = ["AuthenticatedActor", "SessionTokenClaims"]
