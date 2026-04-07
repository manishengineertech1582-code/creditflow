"""YAML and environment-backed configuration loader for the foundation layer."""

from __future__ import annotations

import os
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

import yaml
from pydantic import ValidationError

from backend.common.constants import DEFAULT_CONFIG_PATH
from backend.common.exceptions import ConfigurationError
from backend.config.models import ApplicationConfig

OverrideParser = Callable[[str], Any]
OverrideSpec = tuple[tuple[str, ...], OverrideParser]


def _read_yaml_config(path: Path) -> dict[str, Any]:
    """Read a YAML configuration file into a dictionary."""

    if not path.exists():
        raise ConfigurationError(f"Configuration file does not exist: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ConfigurationError(f"Expected mapping at root of config file: {path}")
    return data


def _parse_bool(value: str) -> bool:
    """Parse a string environment value into a boolean."""

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "enabled", "on"}:
        return True
    if normalized in {"0", "false", "no", "disabled", "off"}:
        return False
    raise ConfigurationError(f"Invalid boolean override value: {value!r}")


def _parse_csv(value: str) -> list[str]:
    """Parse a comma-separated environment variable into a list of strings."""

    return [item.strip() for item in value.split(",") if item.strip()]


ENVIRONMENT_OVERRIDE_MAP: dict[str, OverrideSpec] = {
    "ENVIRONMENT": (("environment", "environment"), str),
    "APPLICATION_NAME": (("environment", "application_name"), str),
    "LOG_LEVEL": (("environment", "log_level"), str),
    "APPLICATION_TIMEZONE": (("environment", "timezone"), str),
    "API_HOST": (("api", "host"), str),
    "API_PORT": (("api", "port"), int),
    "API_PREFIX": (("api", "prefix"), str),
    "API_VERSION": (("api", "version"), str),
    "API_DOCS_ENABLED": (("api", "docs_enabled"), _parse_bool),
    "API_RATE_LIMIT_ENABLED": (("api", "rate_limit_enabled"), _parse_bool),
    "API_RATE_LIMIT_MAX_REQUESTS": (("api", "rate_limit_max_requests"), int),
    "API_RATE_LIMIT_WINDOW_SECONDS": (("api", "rate_limit_window_seconds"), int),
    "GOOGLE_CLOUD_PROJECT": (("gcp", "project_id"), str),
    "GOOGLE_CLOUD_REGION": (("gcp", "region"), str),
    "SERVICE_ACCOUNT_EMAIL": (("gcp", "service_account_email"), str),
    "KMS_KEY_NAME": (("gcp", "kms_key_name"), str),
    "PRIMARY_REASONING_MODEL": (("model_routing", "primary_reasoning_model"), str),
    "SECONDARY_SYNTHESIS_MODEL": (("model_routing", "secondary_synthesis_model"), str),
    "EMBEDDING_MODEL": (("model_routing", "embedding_model"), str),
    "REQUIRED_AGENTS": (("agents", "required"), _parse_csv),
    "AGENT_MAX_RETRY_ATTEMPTS": (("agents", "max_retry_attempts"), int),
    "TYPED_CLASS_REQUIRED": (("agents", "interface", "typed_class_required"), _parse_bool),
    "PLAN_STEP_REQUIRED": (("agents", "interface", "plan_step_required"), _parse_bool),
    "VALIDATE_INPUT_REQUIRED": (("agents", "interface", "validate_input_required"), _parse_bool),
    "VALIDATE_OUTPUT_REQUIRED": (("agents", "interface", "validate_output_required"), _parse_bool),
    "IDEMPOTENT_EXECUTION_REQUIRED": (("agents", "interface", "idempotent_execution_required"), _parse_bool),
    "ISOLATED_TESTABILITY_REQUIRED": (("agents", "interface", "isolated_testability_required"), _parse_bool),
    "RETRIEVAL_STRATEGY": (("retrieval", "strategy"), str),
    "RETRIEVAL_BACKEND_KIND": (("retrieval", "backend_kind"), str),
    "DENSE_INDEX_ENABLED": (("retrieval", "dense_index_enabled"), _parse_bool),
    "KEYWORD_INDEX_ENABLED": (("retrieval", "keyword_index_enabled"), _parse_bool),
    "SECTION_AWARE_INDEXING": (("retrieval", "section_aware_indexing"), _parse_bool),
    "CITATION_REQUIRED": (("retrieval", "citation_required"), _parse_bool),
    "RETRIEVAL_PROVIDER_NAME": (("retrieval", "provider_name"), str),
    "RETRIEVAL_PROVIDER_INDEX_ID": (("retrieval", "provider_index_id"), str),
    "RETRIEVAL_PROVIDER_NAMESPACE": (("retrieval", "provider_namespace"), str),
    "DEFAULT_RETRIEVAL_TOP_K": (("retrieval", "default_top_k"), int),
    "REQUIRED_EVAL_METRICS": (("evaluation", "required_metrics"), _parse_csv),
    "RELEASE_GATE_REQUIRED": (("evaluation", "release_gate_required"), _parse_bool),
    "TRACING_ENABLED": (("observability", "tracing_enabled"), _parse_bool),
    "STRUCTURED_LOGGING_ENABLED": (("observability", "structured_logging_enabled"), _parse_bool),
    "METRICS_ENABLED": (("observability", "metrics_enabled"), _parse_bool),
    "OTEL_EXPORTER_OTLP_ENDPOINT": (("observability", "otel_endpoint"), str),
    "OTEL_SERVICE_NAME": (("observability", "otel_service_name"), str),
    "SENTRY_DSN": (("observability", "sentry_dsn"), str),
    "AUTH_ENABLED": (("auth", "enabled"), _parse_bool),
    "AUTH_MODE": (("auth", "mode"), str),
    "AUTH_HEADER_NAME": (("auth", "header_name"), str),
    "AUTH_SCHEME": (("auth", "scheme"), str),
    "AUTH_TENANT_HEADER_NAME": (("auth", "tenant_header_name"), str),
    "AUTH_SESSION_TTL_SECONDS": (("auth", "session_ttl_seconds"), int),
    "AUTH_SESSION_SECRET": (("auth", "session_secret"), str),
    "AUTH_ALLOW_STATIC_TOKEN_FALLBACK": (("auth", "allow_static_token_fallback"), _parse_bool),
    "STORAGE_BACKEND": (("storage", "development_backend"), str),
    "LOCAL_STORAGE_DIRECTORY": (("storage", "local_data_directory"), str),
    "SQLITE_DATABASE_PATH": (("storage", "sqlite_database_path"), str),
    "DATABASE_URL": (("storage", "database_url"), str),
    "UPLOADS_DIRECTORY": (("storage", "uploads_directory"), str),
    "UPLOAD_BACKEND_KIND": (("storage", "upload_backend_kind"), str),
    "OBJECT_STORAGE_PROVIDER_NAME": (("storage", "object_storage_provider_name"), str),
    "OBJECT_STORAGE_PREFIX": (("storage", "object_storage_prefix"), str),
    "BIGQUERY_DATASET": (("storage", "bigquery_dataset"), str),
    "DOCUMENT_BUCKET": (("storage", "document_bucket"), str),
    "ARTIFACT_BUCKET": (("storage", "artifact_bucket"), str),
    "VECTOR_INDEX_ID": (("storage", "vector_index_id"), str),
    "PUBSUB_INGEST_TOPIC": (("workflow", "ingest_topic"), str),
    "PUBSUB_ANALYSIS_TOPIC": (("workflow", "analysis_topic"), str),
    "PUBSUB_HITL_TOPIC": (("workflow", "hitl_topic"), str),
    "PUBSUB_DLQ_TOPIC": (("workflow", "dead_letter_topic"), str),
    "WORKFLOW_IDEMPOTENCY_NAMESPACE": (("workflow", "idempotency_namespace"), str),
}


def _set_nested_value(mapping: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    """Set a nested dictionary value while creating parent keys as needed."""

    cursor = mapping
    for part in path[:-1]:
        existing = cursor.get(part)
        if existing is None:
            existing = {}
            cursor[part] = existing
        if not isinstance(existing, dict):
            raise ConfigurationError(f"Cannot apply override to non-mapping path: {'.'.join(path)}")
        cursor = existing
    cursor[path[-1]] = value


def _apply_environment_overrides(raw_config: dict[str, Any]) -> dict[str, Any]:
    """Apply supported environment variable overrides to a YAML-backed config."""

    resolved = deepcopy(raw_config)
    for env_var, (path, parser) in ENVIRONMENT_OVERRIDE_MAP.items():
        raw_value = os.getenv(env_var)
        if raw_value is None or raw_value == "":
            continue
        _set_nested_value(resolved, path, parser(raw_value))
    return resolved


def resolve_config_path(config_path: str | Path | None = None) -> Path:
    """Resolve the config path from an argument or environment variable."""

    explicit_path = config_path if config_path is not None else os.getenv("CONFIG_PATH", DEFAULT_CONFIG_PATH)
    return Path(explicit_path).resolve()


def load_application_config(config_path: str | Path | None = None) -> ApplicationConfig:
    """Load and validate application configuration from YAML plus environment overrides."""

    path = resolve_config_path(config_path)
    yaml_data = _read_yaml_config(path)
    resolved_config = _apply_environment_overrides(yaml_data)
    resolved_config["config_path"] = path
    try:
        return ApplicationConfig.model_validate(resolved_config)
    except ValidationError as exc:
        raise ConfigurationError(f"Configuration validation failed for {path}: {exc}") from exc
