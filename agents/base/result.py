"""Generic execution result wrapper for agent invocations."""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import Field

from agents.base.types import AgentExecutionStatus, AgentName, ConfidenceLevel
from backend.schemas.common import StrictModel

PayloadT = TypeVar("PayloadT")


class AgentExecutionResult(StrictModel, Generic[PayloadT]):
    """Retry-safe wrapper for agent execution status, metadata, and payload."""

    request_id: str = Field(..., description="Identifier for the originating request.")
    idempotency_key: str = Field(..., description="Idempotency key associated with the execution.")
    agent_name: AgentName = Field(..., description="Canonical agent identifier.")
    status: AgentExecutionStatus = Field(..., description="Lifecycle status for the execution.")
    attempt: int = Field(..., ge=1, description="Current execution attempt.")
    max_attempts: int = Field(..., ge=1, description="Maximum allowed attempts.")
    started_at: datetime | None = Field(default=None, description="Execution start timestamp.")
    completed_at: datetime | None = Field(default=None, description="Execution completion timestamp.")
    confidence_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Optional normalized confidence score for the payload.",
    )
    confidence_level: ConfidenceLevel | None = Field(
        default=None,
        description="Optional human-readable confidence band derived from confidence_score.",
    )
    payload: PayloadT | None = Field(default=None, description="Structured payload returned by the agent.")
    warnings: list[str] = Field(default_factory=list, description="Non-fatal execution warnings.")
    errors: list[str] = Field(default_factory=list, description="Structured error descriptions.")
    observability_tags: list[str] = Field(
        default_factory=list,
        description="Tags or dimensions that can be emitted into logs and metrics.",
    )
