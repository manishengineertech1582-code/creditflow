"""Structured credit memo contracts."""

from __future__ import annotations

from pydantic import Field

from backend.schemas.common import BaseAgentRequest, BaseAgentResponse, StrictModel


class MemoCitation(StrictModel):
    """Citation used in memo sections and recommendations."""

    citation_id: str = Field(..., description="Stable citation identifier.")
    document_id: str = Field(..., description="Referenced source document identifier.")
    section_id: str | None = Field(default=None, description="Referenced section identifier within the document.")
    page_number: int | None = Field(default=None, ge=1, description="Referenced page number where available.")
    excerpt: str = Field(..., description="Short excerpt shown to analysts for evidence review.")
    file_name: str | None = Field(default=None, description="Source file name for the citation.")
    extraction_method: str | None = Field(default=None, description="Extraction method used for the cited evidence.")
    ocr_used: bool = Field(default=False, description="Whether OCR contributed to the cited evidence.")
    confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="Extraction confidence for the evidence.")


class MemoRetrievalDiagnostic(StrictModel):
    """Visible retrieval diagnostics for memo review and audit."""

    agent_name: str = Field(..., description="Agent that issued the retrieval query.")
    query: str = Field(..., description="Executed retrieval query.")
    hit_count: int = Field(..., ge=0, description="Total retrieval hits returned for the query.")
    source_document_ids: list[str] = Field(
        default_factory=list,
        description="Source document identifiers covered by the retrieval results.",
    )
    page_coverage: list[int] = Field(
        default_factory=list,
        description="Sorted page numbers covered by the retrieval results.",
    )
    top_hits: list[MemoCitation] = Field(
        default_factory=list,
        description="Top retrieval hits retained for analyst inspection.",
    )


class MemoAttributedValue(StrictModel):
    """Drillable memo value that must remain traceable to source evidence."""

    value_id: str = Field(..., description="Stable identifier for the attributed memo value.")
    label: str = Field(..., description="Analyst-facing label for the value.")
    value: str = Field(..., description="Rendered value shown in the memo UI.")
    supporting_text: str | None = Field(
        default=None,
        description="Optional context explaining how the value should be interpreted.",
    )
    citations: list[MemoCitation] = Field(
        ...,
        min_length=1,
        description="Citation-backed evidence supporting the rendered value.",
    )


class MemoSection(StrictModel):
    """Structured memo section with bounded narrative and citation support."""

    section_id: str = Field(..., description="Stable memo section identifier.")
    title: str = Field(..., description="Section title.")
    summary: str = Field(..., description="Structured summary for the section.")
    bullet_points: list[str] = Field(
        default_factory=list,
        description="Key points for the section represented as bounded statements.",
    )
    citations: list[MemoCitation] = Field(
        default_factory=list,
        description="Citations supporting the section content.",
    )
    retrieval_diagnostics: list[MemoRetrievalDiagnostic] = Field(
        default_factory=list,
        description="Retrieval diagnostics supporting the section where live retrieval was used.",
    )
    attributed_values: list[MemoAttributedValue] = Field(
        default_factory=list,
        description="Value-level evidence records that analysts can drill into directly from the memo UI.",
    )
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence for the section.")


class MemoSkippedAnalysis(StrictModel):
    """Explicit skipped-analysis record for partial underwriting packages."""

    analysis_id: str = Field(..., description="Stable identifier for the skipped analysis.")
    analysis_label: str = Field(..., description="Analyst-facing name for the skipped analysis.")
    reason: str = Field(..., description="Why the analysis was skipped.")
    required_document_types: list[str] = Field(
        default_factory=list,
        description="Document types required to enable the analysis.",
    )
    blocking: bool = Field(
        default=False,
        description="Whether the missing analysis is a blocking issue for the current workflow state.",
    )
    call_to_action: str = Field(..., description="Analyst-facing instruction to restore the analysis.")


class CreditMemoPayload(StrictModel):
    """Structured underwriting memo payload."""

    memo_id: str = Field(..., description="Stable memo identifier.")
    deal_summary: MemoSection = Field(..., description="Deal overview section.")
    borrower_overview: MemoSection = Field(..., description="Borrower overview section.")
    financial_analysis_section: MemoSection = Field(..., description="Financial analysis section.")
    covenant_section: MemoSection = Field(..., description="Covenant analysis section.")
    industry_risk_section: MemoSection = Field(..., description="Industry risk section.")
    key_risks_section: MemoSection = Field(..., description="Key risks section.")
    mitigants_section: MemoSection = Field(..., description="Mitigants section.")
    recommendation: str = Field(..., description="Structured recommendation statement.")
    risk_rating_recommendation: str = Field(..., description="Recommended internal risk rating.")
    citations: list[MemoCitation] = Field(
        default_factory=list,
        description="Top-level citations supporting memo-level recommendations.",
    )
    skipped_analyses: list[MemoSkippedAnalysis] = Field(
        default_factory=list,
        description="Structured skipped-analysis records retained for analyst review.",
    )
    section_confidence_scores: dict[str, float] = Field(
        default_factory=dict,
        description="Per-section confidence scores keyed by section identifier.",
    )


class CreditMemoRequest(BaseAgentRequest):
    """Request contract for credit memo assembly."""

    borrower_id: str = Field(..., description="Stable borrower identifier.")
    deal_id: str = Field(..., description="Stable deal identifier.")
    requested_sections: list[str] = Field(
        default_factory=list,
        description="Optional subset of sections requested for regeneration or assembly.",
    )


class CreditMemoResponse(BaseAgentResponse):
    """Response contract for a structured credit memo."""

    payload: CreditMemoPayload = Field(..., description="Structured credit memo payload.")
