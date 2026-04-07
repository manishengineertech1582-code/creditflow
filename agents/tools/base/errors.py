"""Typed exceptions for the shared tooling layer."""

from __future__ import annotations


class ToolValidationError(ValueError):
    """Raised when tool input or output validation fails."""


class ToolExecutionError(RuntimeError):
    """Raised when a tool fails during execution."""


class ToolContractError(ValueError):
    """Raised when a tool contract is incomplete or internally inconsistent."""
