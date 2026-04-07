"""Integration tests for FastAPI application startup and router registration."""

from __future__ import annotations

from fastapi import FastAPI


def test_app_starts_with_container_and_openapi(client) -> None:
    assert isinstance(client.app, FastAPI)
    assert hasattr(client.app.state, "container")

    response = client.get("/api/v1/openapi.json")

    assert response.status_code == 200
    assert "paths" in response.json()
