"""Typed contracts for tool-layer boundaries."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import Field

from agents.tools.base.types import ToolCapability
from backend.common.enums import DocumentType
from backend.schemas.common import StrictModel


class ToolFailureMode(StrictModel):
    """Machine-readable failure mode for a tool contract."""

    code: str = Field(..., description="Stable failure code.")
    description: str = Field(..., description="Human-readable failure description.")
    retryable: bool = Field(..., description="Whether callers may retry safely.")


class ToolContractSpec(StrictModel):
    """Declarative specification of a tool boundary."""

    tool_name: str = Field(..., description="Canonical tool name.")
    capability: ToolCapability = Field(..., description="Capability category exposed by the tool.")
    input_schema_name: str = Field(..., description="Input schema type name.")
    output_schema_name: str = Field(..., description="Output schema type name.")
    failure_modes: list[ToolFailureMode] = Field(
        default_factory=list,
        description="Enumerated failure modes for the tool contract.",
    )
    boundary_rules: list[str] = Field(
        default_factory=list,
        description="Non-negotiable boundary rules for callers and implementers.",
    )


class RetrievalToolInput(StrictModel):
    """Input contract for retrieval operations."""

    request_id: str = Field(..., description="Parent request identifier.")
    query: str = Field(..., description="Evidence retrieval query.")
    top_k: int = Field(default=10, ge=1, le=100, description="Maximum results to retrieve.")
    document_filters: list[str] = Field(
        default_factory=list,
        description="Optional document-level filters applied by the retrieval layer.",
    )
    company_filters: list[str] = Field(
        default_factory=list,
        description="Optional company-name filters applied by the retrieval layer.",
    )
    document_type_filters: list[DocumentType] = Field(
        default_factory=list,
        description="Optional document-type filters applied by the retrieval layer.",
    )
    filing_date_from: date | None = Field(default=None, description="Optional inclusive lower filing-date bound.")
    filing_date_to: date | None = Field(default=None, description="Optional inclusive upper filing-date bound.")


class RetrievalResultItem(StrictModel):
    """Single typed retrieval result."""

    document_id: str = Field(..., description="Matched document identifier.")
    citation_id: str = Field(..., description="Stable citation identifier for the matched evidence.")
    document_type: DocumentType = Field(..., description="Matched document type.")
    file_name: str = Field(..., description="Matched file name.")
    section_id: str | None = Field(default=None, description="Matched section identifier.")
    page_number: int | None = Field(default=None, ge=1, description="Matched page number where available.")
    score: float = Field(..., description="Retrieval score for ranking.")
    snippet: str = Field(..., description="Short matched snippet.")
    extraction_method: str | None = Field(default=None, description="Extraction method used for the matched evidence.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the matched evidence.")
    confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="Extraction confidence for the matched evidence.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible retrieval metadata bag.",
    )


class RetrievalToolOutput(StrictModel):
    """Output contract for retrieval operations."""

    request_id: str = Field(..., description="Parent request identifier.")
    query: str = Field(..., description="Executed retrieval query.")
    results: list[RetrievalResultItem] = Field(default_factory=list, description="Retrieved evidence results.")


class DocumentParserToolInput(StrictModel):
    """Input contract for document parsing operations."""

    request_id: str = Field(..., description="Parent request identifier.")
    document_id: str = Field(..., description="Document identifier to parse.")
    parser_strategy: str = Field(..., description="Named parsing strategy to apply.")


class DocumentSection(StrictModel):
    """Parsed document section."""

    section_id: str = Field(..., description="Stable section identifier.")
    title: str | None = Field(default=None, description="Optional section title.")
    text: str = Field(..., description="Normalized section text.")
    page_numbers: list[int] = Field(default_factory=list, description="Source page numbers.")
    citation_id: str | None = Field(default=None, description="Stable citation identifier for the section.")
    extraction_method: str | None = Field(default=None, description="Extraction method used for the section.")
    confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="Extraction confidence for the section.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Forward-compatible section metadata bag.",
    )


class DocumentParserToolOutput(StrictModel):
    """Output contract for document parsing operations."""

    request_id: str = Field(..., description="Parent request identifier.")
    document_id: str = Field(..., description="Document identifier.")
    sections: list[DocumentSection] = Field(default_factory=list, description="Parsed document sections.")


class FinancialCalculatorToolInput(StrictModel):
    """Input contract for deterministic financial calculations."""

    request_id: str = Field(..., description="Parent request identifier.")
    formula_name: str = Field(..., description="Named formula to execute.")
    inputs: dict[str, float] = Field(..., description="Normalized numeric inputs.")
    units: dict[str, str] = Field(default_factory=dict, description="Units for each input where applicable.")


class FinancialCalculatorToolOutput(StrictModel):
    """Output contract for deterministic financial calculations."""

    request_id: str = Field(..., description="Parent request identifier.")
    output_value: float = Field(..., description="Calculated output value.")
    unit: str = Field(..., description="Output unit of measure.")
    trace_id: str = Field(..., description="Trace identifier for downstream calculation lineage.")


class MarketDataToolInput(StrictModel):
    """Input contract for market data lookups."""

    request_id: str = Field(..., description="Parent request identifier.")
    sector: str = Field(..., description="Sector or market category.")
    geography: str | None = Field(default=None, description="Optional geographic filter.")
    metrics: list[str] = Field(default_factory=list, description="Requested market metrics.")


class MarketDataPoint(StrictModel):
    """Single market data point returned by a provider wrapper."""

    metric_name: str = Field(..., description="Metric identifier.")
    value: float = Field(..., description="Metric value.")
    unit: str = Field(..., description="Metric unit.")
    as_of_date: str | None = Field(default=None, description="As-of date if available.")


class MarketDataToolOutput(StrictModel):
    """Output contract for market data lookups."""

    request_id: str = Field(..., description="Parent request identifier.")
    sector: str = Field(..., description="Sector used for the lookup.")
    data_points: list[MarketDataPoint] = Field(default_factory=list, description="Returned market data points.")


RETRIEVAL_TOOL_CONTRACT = ToolContractSpec(
    tool_name="retrieval_tool",
    capability=ToolCapability.RETRIEVAL,
    input_schema_name="RetrievalToolInput",
    output_schema_name="RetrievalToolOutput",
    failure_modes=[
        ToolFailureMode(code="INVALID_QUERY", description="The retrieval query is invalid.", retryable=False),
        ToolFailureMode(code="INDEX_UNAVAILABLE", description="Retrieval index unavailable.", retryable=True),
    ],
    boundary_rules=[
        "The tool may retrieve evidence only; it must not interpret underwriting outcomes.",
        "The tool must return typed results with ranking scores and document references.",
    ],
)

DOCUMENT_PARSER_TOOL_CONTRACT = ToolContractSpec(
    tool_name="document_parser_tool",
    capability=ToolCapability.DOCUMENT_PARSING,
    input_schema_name="DocumentParserToolInput",
    output_schema_name="DocumentParserToolOutput",
    failure_modes=[
        ToolFailureMode(code="UNSUPPORTED_FORMAT", description="Unsupported document format.", retryable=False),
        ToolFailureMode(code="PARSER_TIMEOUT", description="Parser timeout.", retryable=True),
    ],
    boundary_rules=[
        "The tool may normalize document structure but must not infer credit conclusions.",
        "The tool must preserve document and page lineage for downstream citation creation.",
    ],
)

FINANCIAL_CALCULATOR_TOOL_CONTRACT = ToolContractSpec(
    tool_name="financial_calculator_tool",
    capability=ToolCapability.FINANCIAL_CALCULATION,
    input_schema_name="FinancialCalculatorToolInput",
    output_schema_name="FinancialCalculatorToolOutput",
    failure_modes=[
        ToolFailureMode(code="INVALID_FORMULA", description="Unknown formula requested.", retryable=False),
        ToolFailureMode(code="MISSING_INPUT", description="Required numeric input missing.", retryable=False),
    ],
    boundary_rules=[
        "The tool must be deterministic for identical inputs.",
        "The tool must emit enough information for downstream calculation tracing.",
    ],
)

MARKET_DATA_TOOL_CONTRACT = ToolContractSpec(
    tool_name="market_data_tool",
    capability=ToolCapability.MARKET_DATA,
    input_schema_name="MarketDataToolInput",
    output_schema_name="MarketDataToolOutput",
    failure_modes=[
        ToolFailureMode(code="PROVIDER_UNAVAILABLE", description="External provider unavailable.", retryable=True),
        ToolFailureMode(code="INVALID_METRIC", description="Requested metric unsupported.", retryable=False),
    ],
    boundary_rules=[
        "The tool may expose normalized market data only; it must not generate underwriting recommendations.",
        "The tool must preserve as-of dates and metric units for downstream comparability.",
    ],
)
