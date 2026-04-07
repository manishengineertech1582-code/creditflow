"""Unit tests for structured logging helpers."""

from __future__ import annotations

import io
import json
import logging

from backend.common.logging import StructuredLogFormatter, configure_logging, get_logger, log_event
from backend.common.trace import trace_scope


def test_structured_log_formatter_includes_trace_fields() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("tests.logging.formatter")
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        StructuredLogFormatter(
            application_name="creditflow-intelligence-platform",
            environment="local",
        )
    )
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    with trace_scope(request_id="req_log_001", trace_id="trace_log_001", workflow_id="workflow_log_001"):
        log_event(
            logger,
            logging.INFO,
            "structured_log_test",
            borrower_id="borrower_log_001",
        )

    payload = json.loads(stream.getvalue().strip())
    assert payload["event"] == "structured_log_test"
    assert payload["request_id"] == "req_log_001"
    assert payload["trace_id"] == "trace_log_001"
    assert payload["workflow_id"] == "workflow_log_001"
    assert payload["fields"]["borrower_id"] == "borrower_log_001"


def test_configure_logging_is_idempotent_for_structured_handler() -> None:
    root_logger = logging.getLogger()
    original_handlers = list(root_logger.handlers)
    original_level = root_logger.level

    try:
        for handler in list(root_logger.handlers):
            root_logger.removeHandler(handler)

        configure_logging(
            application_name="creditflow-intelligence-platform",
            environment="local",
            level="INFO",
        )
        configure_logging(
            application_name="creditflow-intelligence-platform",
            environment="local",
            level="DEBUG",
        )

        structured_handlers = [
            handler
            for handler in root_logger.handlers
            if isinstance(getattr(handler, "formatter", None), StructuredLogFormatter)
        ]
        assert len(structured_handlers) == 1
        assert root_logger.level == logging.DEBUG
    finally:
        for handler in list(root_logger.handlers):
            root_logger.removeHandler(handler)
        for handler in original_handlers:
            root_logger.addHandler(handler)
        root_logger.setLevel(original_level)
