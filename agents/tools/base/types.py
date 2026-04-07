"""Shared types for tool contract definitions."""

from __future__ import annotations

from enum import Enum


class ToolExecutionStatus(str, Enum):
    """Lifecycle states for tool execution."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    RETRYABLE_FAILURE = "RETRYABLE_FAILURE"


class ToolCapability(str, Enum):
    """Canonical categories for reusable agent tools."""

    RETRIEVAL = "retrieval"
    DOCUMENT_PARSING = "document_parsing"
    FINANCIAL_CALCULATION = "financial_calculation"
    MARKET_DATA = "market_data"
    CITATION_BUILDING = "citation_building"
