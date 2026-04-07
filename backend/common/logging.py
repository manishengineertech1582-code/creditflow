"""Structured logging helpers for the local runtime and release-readiness flows."""

from __future__ import annotations

import json
import logging
from typing import Any

from backend.common.auth import get_authenticated_actor
from backend.common.tenancy import get_tenant_context
from backend.common.time import utc_now_iso
from backend.common.trace import get_trace_context

_STRUCTURED_HANDLER_MARKER = "_creditflow_structured_handler"


def build_log_payload(
    record: logging.LogRecord,
    *,
    application_name: str,
    environment: str,
) -> dict[str, Any]:
    """Build a structured log payload from a standard log record."""

    trace_context = get_trace_context()
    actor = get_authenticated_actor()
    tenant_context = get_tenant_context()
    payload: dict[str, Any] = {
        "timestamp": utc_now_iso(),
        "level": record.levelname,
        "logger": record.name,
        "application_name": application_name,
        "environment": environment,
        "message": record.getMessage(),
        "event": getattr(record, "event", None),
        "request_id": getattr(record, "request_id", None) or trace_context.request_id,
        "trace_id": getattr(record, "trace_id", None) or trace_context.trace_id,
        "workflow_id": getattr(record, "workflow_id", None) or trace_context.workflow_id,
        "tenant_id": getattr(record, "tenant_id", None) or tenant_context.tenant_id,
        "tenant_override": getattr(record, "tenant_override", None) or tenant_context.admin_override,
        "actor_id": getattr(record, "actor_id", None) or (actor.actor_id if actor is not None else None),
        "session_id": getattr(record, "session_id", None) or (actor.session_id if actor is not None else None),
    }
    structured_fields = getattr(record, "structured_fields", None)
    if structured_fields:
        payload["fields"] = structured_fields
    if record.exc_info:
        payload["exception"] = logging.Formatter().formatException(record.exc_info)
    return {key: value for key, value in payload.items() if value is not None}


class StructuredLogFormatter(logging.Formatter):
    """JSON formatter that enriches records with trace context."""

    def __init__(self, *, application_name: str, environment: str) -> None:
        super().__init__()
        self._application_name = application_name
        self._environment = environment

    def format(self, record: logging.LogRecord) -> str:
        payload = build_log_payload(
            record,
            application_name=self._application_name,
            environment=self._environment,
        )
        return json.dumps(payload, default=str)


def configure_logging(*, application_name: str, environment: str, level: str) -> None:
    """Attach a single structured handler to the root logger."""

    root_logger = logging.getLogger()
    resolved_level = getattr(logging, level.upper(), logging.INFO)
    root_logger.setLevel(resolved_level)
    existing_handler = next(
        (handler for handler in root_logger.handlers if getattr(handler, _STRUCTURED_HANDLER_MARKER, False)),
        None,
    )
    formatter = StructuredLogFormatter(application_name=application_name, environment=environment)
    if existing_handler is None:
        handler = logging.StreamHandler()
        setattr(handler, _STRUCTURED_HANDLER_MARKER, True)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)
        return
    existing_handler.setFormatter(formatter)


def get_logger(name: str) -> logging.Logger:
    """Return a standard logger for the requested module or service."""

    return logging.getLogger(name)


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    message: str | None = None,
    **fields: Any,
) -> None:
    """Emit a structured application event through the standard logging stack."""

    request_id = fields.pop("request_id", None)
    trace_id = fields.pop("trace_id", None)
    workflow_id = fields.pop("workflow_id", None)
    tenant_id = fields.pop("tenant_id", None)
    tenant_override = fields.pop("tenant_override", None)
    actor_id = fields.pop("actor_id", None)
    session_id = fields.pop("session_id", None)
    logger.log(
        level,
        message or event.replace("_", " "),
        extra={
            "event": event,
            "request_id": request_id,
            "trace_id": trace_id,
            "workflow_id": workflow_id,
            "tenant_id": tenant_id,
            "tenant_override": tenant_override,
            "actor_id": actor_id,
            "session_id": session_id,
            "structured_fields": fields,
        },
    )
