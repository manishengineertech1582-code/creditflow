"""Lean shared type aliases used across the foundation layer."""

from __future__ import annotations

from datetime import datetime
from typing import Any, NewType, TypeAlias

JsonValue: TypeAlias = str | int | float | bool | None | dict[str, Any] | list[Any]
JsonDict: TypeAlias = dict[str, JsonValue]
StringMap: TypeAlias = dict[str, str]
NumericMap: TypeAlias = dict[str, float]
ExtensionsMap: TypeAlias = dict[str, JsonValue]

RequestId = NewType("RequestId", str)
TraceId = NewType("TraceId", str)
WorkflowId = NewType("WorkflowId", str)
IdempotencyKey = NewType("IdempotencyKey", str)

Timestamp = datetime
