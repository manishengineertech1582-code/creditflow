"""Unit tests for config models and YAML loading behavior."""

from __future__ import annotations

import pytest

from backend.common.exceptions import ConfigurationError
from backend.config.loader import load_application_config, resolve_config_path


def test_config_loader_reads_yaml_config() -> None:
    config = load_application_config()
    assert config.environment.application_name == "creditflow-intelligence-platform"
    assert config.api.prefix == "/api/v1"
    assert config.gcp.project_id == "creditflow-local"
    assert config.storage.development_backend.value == "in_memory"
    assert config.agents.interface.typed_class_required is True


def test_config_loader_applies_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_PORT", "8011")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "creditflow-test")
    monkeypatch.setenv("REQUIRED_AGENTS", "orchestrator,critic_qa")
    monkeypatch.setenv("TRACING_ENABLED", "false")
    monkeypatch.setenv("STORAGE_BACKEND", "file_backed")
    config = load_application_config()
    assert config.api.port == 8011
    assert config.gcp.project_id == "creditflow-test"
    assert config.agents.required == ["orchestrator", "critic_qa"]
    assert config.storage.development_backend.value == "file_backed"
    assert config.observability.tracing_enabled is False


def test_config_loader_rejects_missing_file() -> None:
    missing_path = resolve_config_path("tests/unit/does_not_exist.yaml")
    with pytest.raises(ConfigurationError):
        load_application_config(missing_path)


def test_resolve_config_path_uses_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONFIG_PATH", "config.yaml")
    assert resolve_config_path().name == "config.yaml"
