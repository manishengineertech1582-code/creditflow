"""ID and idempotency-key helpers used across the foundation layer."""

from __future__ import annotations

import re
from uuid import uuid4

from backend.common.exceptions import IdentifierGenerationError

_PREFIX_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


def _validate_prefix(prefix: str) -> str:
    """Validate an ID prefix before identifier generation."""

    normalized = prefix.strip().lower()
    if not _PREFIX_PATTERN.fullmatch(normalized):
        raise IdentifierGenerationError(
            "Identifier prefixes must start with a letter and contain only lowercase letters, digits, or underscores."
        )
    return normalized


def new_prefixed_id(prefix: str) -> str:
    """Generate a stable prefixed identifier."""

    return f"{_validate_prefix(prefix)}_{uuid4().hex}"


def new_request_id(prefix: str = "req") -> str:
    """Create a request identifier suitable for cross-service tracing."""

    return new_prefixed_id(prefix)


def new_trace_id(prefix: str = "trace") -> str:
    """Create a trace identifier suitable for distributed tracing."""

    return new_prefixed_id(prefix)


def new_workflow_id(prefix: str = "workflow") -> str:
    """Create a workflow identifier for multi-agent execution graphs."""

    return new_prefixed_id(prefix)


def build_citation_id(document_id: str, section_id: str | None = None, page_number: int | None = None) -> str:
    """Create a deterministic citation identifier from stable document lineage."""

    normalized_document_id = document_id.strip()
    if not normalized_document_id:
        raise IdentifierGenerationError("document_id must be non-empty when creating a citation identifier.")
    parts = ["cite", normalized_document_id]
    if section_id:
        parts.append(section_id.strip())
    if page_number is not None:
        parts.append(f"p{page_number}")
    return "::".join(parts)


def new_idempotency_key(namespace: str, request_id: str, scope: str | None = None) -> str:
    """Create a deterministic idempotency key from stable upstream inputs."""

    validated_namespace = _validate_prefix(namespace)
    normalized_request_id = request_id.strip()
    normalized_scope = scope.strip().lower().replace(" ", "_") if scope else "default"
    if not normalized_request_id:
        raise IdentifierGenerationError("request_id must be non-empty when creating an idempotency key.")
    return f"{validated_namespace}:{normalized_scope}:{normalized_request_id}"
