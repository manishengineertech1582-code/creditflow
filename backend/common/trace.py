"""Request and workflow trace-context helpers for local observability."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Iterator

from backend.common.ids import new_request_id, new_trace_id

_REQUEST_ID_CONTEXT: ContextVar[str | None] = ContextVar("creditflow_request_id", default=None)
_TRACE_ID_CONTEXT: ContextVar[str | None] = ContextVar("creditflow_trace_id", default=None)
_WORKFLOW_ID_CONTEXT: ContextVar[str | None] = ContextVar("creditflow_workflow_id", default=None)


@dataclass(slots=True)
class TraceContext:
    """Resolved request-scoped trace metadata."""

    request_id: str | None = None
    trace_id: str | None = None
    workflow_id: str | None = None


@dataclass(slots=True)
class TraceContextTokens:
    """Context variable tokens required to reset trace state safely."""

    request_id: Token[str | None]
    trace_id: Token[str | None]
    workflow_id: Token[str | None]


def get_trace_context() -> TraceContext:
    """Return the current request-scoped trace context."""

    return TraceContext(
        request_id=_REQUEST_ID_CONTEXT.get(),
        trace_id=_TRACE_ID_CONTEXT.get(),
        workflow_id=_WORKFLOW_ID_CONTEXT.get(),
    )


def resolve_trace_context(
    *,
    request_id: str | None = None,
    trace_id: str | None = None,
    workflow_id: str | None = None,
    generate_missing: bool = False,
) -> TraceContext:
    """Resolve a trace context from explicit inputs plus any currently bound context."""

    current = get_trace_context()
    resolved = TraceContext(
        request_id=request_id if request_id is not None else current.request_id,
        trace_id=trace_id if trace_id is not None else current.trace_id,
        workflow_id=workflow_id if workflow_id is not None else current.workflow_id,
    )
    if generate_missing:
        resolved.request_id = resolved.request_id or new_request_id("http")
        resolved.trace_id = resolved.trace_id or new_trace_id()
    return resolved


def bind_trace_context(context: TraceContext) -> TraceContextTokens:
    """Bind a trace context into the current execution context."""

    return TraceContextTokens(
        request_id=_REQUEST_ID_CONTEXT.set(context.request_id),
        trace_id=_TRACE_ID_CONTEXT.set(context.trace_id),
        workflow_id=_WORKFLOW_ID_CONTEXT.set(context.workflow_id),
    )


def reset_trace_context(tokens: TraceContextTokens) -> None:
    """Reset the current execution context to the previous trace values."""

    _REQUEST_ID_CONTEXT.reset(tokens.request_id)
    _TRACE_ID_CONTEXT.reset(tokens.trace_id)
    _WORKFLOW_ID_CONTEXT.reset(tokens.workflow_id)


@contextmanager
def trace_scope(
    *,
    request_id: str | None = None,
    trace_id: str | None = None,
    workflow_id: str | None = None,
    generate_missing: bool = False,
) -> Iterator[TraceContext]:
    """Temporarily bind trace context for a request or workflow scope."""

    resolved = resolve_trace_context(
        request_id=request_id,
        trace_id=trace_id,
        workflow_id=workflow_id,
        generate_missing=generate_missing,
    )
    tokens = bind_trace_context(resolved)
    try:
        yield resolved
    finally:
        reset_trace_context(tokens)
