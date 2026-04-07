"""Integration tests for the health endpoint."""

from __future__ import annotations


def test_health_endpoint_returns_runtime_status(client) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["storage_backend"] == "in_memory"
    assert body["api_version"] == "v1"
    assert body["dependencies"]["observability"] == "enabled"
    assert body["dependencies"]["auth"] == "enabled"
    assert response.headers["X-Request-ID"].startswith("http_")
    assert response.headers["X-Trace-ID"].startswith("trace_")
