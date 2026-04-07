"""Integration tests for the version endpoint."""

from __future__ import annotations


def test_version_endpoint_returns_application_metadata(client) -> None:
    response = client.get("/api/v1/version")

    assert response.status_code == 200
    body = response.json()
    assert body["application_name"] == "creditflow-intelligence-platform"
    assert body["api_version"] == "v1"
    assert body["schema_version"] == "1.0.0"
