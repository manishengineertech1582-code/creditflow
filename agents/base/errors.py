"""Typed exceptions for agent and tool boundary enforcement."""

from __future__ import annotations


class AgentValidationError(ValueError):
    """Raised when an agent request fails contract validation."""


class AgentExecutionError(RuntimeError):
    """Raised when agent execution fails within the allowed contract boundary."""


class AgentOutputError(ValueError):
    """Raised when an agent produces invalid or incomplete structured output."""


class ToolInvocationError(RuntimeError):
    """Raised when a required tool fails to execute within its declared contract."""
