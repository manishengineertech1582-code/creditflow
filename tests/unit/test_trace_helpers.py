"""Unit tests for trace-context helpers."""

from __future__ import annotations

from backend.common.trace import get_trace_context, resolve_trace_context, trace_scope


def test_trace_scope_generates_context_and_restores_previous_state() -> None:
    assert get_trace_context().request_id is None
    assert get_trace_context().trace_id is None
    assert get_trace_context().workflow_id is None

    with trace_scope(generate_missing=True) as outer_context:
        assert outer_context.request_id is not None
        assert outer_context.request_id.startswith("http_")
        assert outer_context.trace_id is not None
        assert outer_context.trace_id.startswith("trace_")
        assert get_trace_context().request_id == outer_context.request_id

        with trace_scope(workflow_id="workflow_trace_test_001") as inner_context:
            assert inner_context.request_id == outer_context.request_id
            assert inner_context.trace_id == outer_context.trace_id
            assert inner_context.workflow_id == "workflow_trace_test_001"

        assert get_trace_context().workflow_id is None
        assert get_trace_context().request_id == outer_context.request_id

    assert get_trace_context().request_id is None
    assert get_trace_context().trace_id is None
    assert get_trace_context().workflow_id is None


def test_resolve_trace_context_prefers_explicit_values() -> None:
    with trace_scope(request_id="req_existing", trace_id="trace_existing", workflow_id="workflow_existing"):
        resolved = resolve_trace_context(request_id="req_override", workflow_id="workflow_override")

    assert resolved.request_id == "req_override"
    assert resolved.trace_id == "trace_existing"
    assert resolved.workflow_id == "workflow_override"
