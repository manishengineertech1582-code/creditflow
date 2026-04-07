"""Shared enums for agent execution contracts."""

from __future__ import annotations

from enum import Enum


class AgentName(str, Enum):
    """Canonical agent identifiers used throughout the system."""

    ORCHESTRATOR = "orchestrator"
    FINANCIAL_ANALYST = "financial_analyst"
    COVENANT_COMPLIANCE = "covenant_compliance"
    INDUSTRY_RISK = "industry_risk"
    CRITIC_QA = "critic_qa"


class AgentExecutionStatus(str, Enum):
    """Lifecycle states for retry-safe agent execution."""

    PENDING = "PENDING"
    VALIDATED = "VALIDATED"
    PLANNED = "PLANNED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    RETRYABLE_FAILURE = "RETRYABLE_FAILURE"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class ConfidenceLevel(str, Enum):
    """Human-readable confidence band for downstream presentation."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ToolName(str, Enum):
    """Canonical tool identifiers used by agents."""

    RETRIEVAL = "retrieval_tool"
    DOCUMENT_PARSER = "document_parser_tool"
    FINANCIAL_CALCULATOR = "financial_calculator_tool"
    MARKET_DATA = "market_data_tool"
    CITATION_BUILDER = "citation_builder_tool"
