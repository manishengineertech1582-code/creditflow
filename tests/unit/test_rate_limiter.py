"""Unit tests for transport-level request guards."""

from __future__ import annotations

from backend.api.guards import InMemoryRateLimiter


def test_in_memory_rate_limiter_enforces_window_budget() -> None:
    limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)

    assert limiter.allow("tenant_alpha::actor_001::POST::/api/v1/underwriting/runs") is True
    assert limiter.allow("tenant_alpha::actor_001::POST::/api/v1/underwriting/runs") is True
    assert limiter.allow("tenant_alpha::actor_001::POST::/api/v1/underwriting/runs") is False
