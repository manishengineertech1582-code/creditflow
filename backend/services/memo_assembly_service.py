"""Service that assembles a structured memo from document-backed agent outputs."""

from __future__ import annotations

from dataclasses import dataclass
import re

from agents.orchestrator.schemas import OrchestratorAgentResponse
from backend.common.exceptions import ExtractionError
from backend.common.enums import CovenantStatus, MemoStatus
from backend.common.ids import new_prefixed_id
from backend.common.time import utc_now
from backend.common.utils import deduplicate_preserve_order
from backend.schemas.memo import (
    CreditMemoPayload,
    MemoSkippedAnalysis,
    MemoAttributedValue,
    MemoCitation,
    MemoRetrievalDiagnostic,
    MemoSection,
)
from backend.storage.models import StoredArtifactCitation, StoredDealRecord, StoredExtractedOutputRecord, StoredMemoRecord, StoredWorkflowRecord


@dataclass(slots=True)
class MemoAssemblyService:
    """Build a structured memo only from citation-backed grounded agent outputs."""

    def assemble_memo(
        self,
        *,
        deal: StoredDealRecord,
        workflow: StoredWorkflowRecord,
        orchestrator_response: OrchestratorAgentResponse,
        extracted_outputs: list[StoredExtractedOutputRecord],
        force_rerun: bool = False,
    ) -> StoredMemoRecord:
        """Assemble and return a stored memo record."""

        memo_id = new_prefixed_id("memo")
        artifact_lookup = {artifact.artifact_type: artifact for artifact in extracted_outputs}
        payload = orchestrator_response.payload
        financial = self._required_payload(payload.financial_metrics, artifact_type="financial_metrics")
        covenant = payload.covenant_compliance
        industry = self._required_payload(payload.industry_risk, artifact_type="industry_risk")
        critic = self._required_payload(payload.critic_assessment, artifact_type="critic_assessment")
        citation_lookup = self._citation_lookup(extracted_outputs)

        top_level_citations = self._deduplicated_memo_citations(extracted_outputs, limit=12)
        if not top_level_citations:
            raise ExtractionError(
                f"Workflow '{workflow.workflow_id}' produced no citation-backed evidence and cannot be assembled into a memo."
            )
        financial_citations = self._artifact_citations(artifact_lookup.get("financial_metrics"), artifact_type="financial_metrics")
        covenant_citations = (
            self._artifact_citations(artifact_lookup.get("covenant_compliance"), artifact_type="covenant_compliance")
            if covenant is not None
            else []
        )
        industry_citations = self._artifact_citations(artifact_lookup.get("industry_risk"), artifact_type="industry_risk")
        critic_citations = self._artifact_citations(
            artifact_lookup.get("critic_assessment"),
            artifact_type="critic_assessment",
            allow_empty=True,
        )
        retrieval_diagnostics = payload.retrieval_diagnostics
        covenant_retrieval = (
            self._required_retrieval_diagnostics(
                retrieval_diagnostics,
                section_id="covenant_section",
                agent_names={"covenant_compliance"},
            )
            if covenant is not None
            else []
        )
        industry_retrieval = self._required_retrieval_diagnostics(
            retrieval_diagnostics,
            section_id="industry_risk_section",
            agent_names={"industry_risk"},
        )
        key_risks_retrieval = self._required_retrieval_diagnostics(
            retrieval_diagnostics,
            section_id="key_risks_section",
            agent_names={"critic_qa", "industry_risk", "covenant_compliance"},
        )
        financial_values = self._require_attributed_values(
            self._financial_attributed_values(financial, citation_lookup),
            section_id="financial_analysis_section",
        )
        covenant_values = (
            self._require_attributed_values(
                self._covenant_attributed_values(covenant, citation_lookup),
                section_id="covenant_section",
            )
            if covenant is not None
            else []
        )
        mitigant_values = self._require_attributed_values(
            self._mitigant_attributed_values(financial, covenant, citation_lookup),
            section_id="mitigants_section",
        )

        section_confidence_scores = {
            "deal_summary": orchestrator_response.confidence_score,
            "borrower_overview": orchestrator_response.confidence_score,
            "financial_analysis_section": self._required_agent_confidence(payload.agent_confidence_scores, "financial_analyst"),
            "covenant_section": (
                self._required_agent_confidence(payload.agent_confidence_scores, "covenant_compliance")
                if covenant is not None
                else 0.0
            ),
            "industry_risk_section": self._required_agent_confidence(payload.agent_confidence_scores, "industry_risk"),
            "key_risks_section": max(0.4, orchestrator_response.confidence_score - 0.05),
            "mitigants_section": max(0.4, orchestrator_response.confidence_score - 0.02),
        }

        deal_summary = self._section(
            section_id="deal_summary",
            title="Deal Summary",
            summary=(
                f"Grounded underwriting flow executed for {deal.deal_name}. "
                "Outputs are derived from extracted document evidence, retrieval hits, and traceable calculations."
            ),
            bullet_points=[
                f"Borrower identifier: {deal.borrower_id}",
                f"Workflow identifier: {workflow.workflow_id}",
                "Source documents were registered before underwriting execution.",
                f"Forced rerun requested: {'yes' if force_rerun else 'no'}",
                *[f"Workflow warning: {warning}" for warning in workflow.warnings],
            ],
            citations=top_level_citations[:3],
            retrieval_diagnostics=[],
            attributed_values=[],
            confidence=section_confidence_scores["deal_summary"],
        )
        borrower_overview = self._section(
            section_id="borrower_overview",
            title="Borrower Overview",
            summary="Borrower context is sourced from deal intake metadata and grounded ingested documents.",
            bullet_points=[
                f"Deal name: {deal.deal_name}",
                f"Submitted by: {deal.submitted_by or 'not provided'}",
                f"Sector context: {deal.extensions['sector']}",
                "Document-backed evidence is available in the attached citations.",
            ],
            citations=top_level_citations[:3],
            retrieval_diagnostics=[],
            attributed_values=[],
            confidence=section_confidence_scores["borrower_overview"],
        )
        financial_section = self._section(
            section_id="financial_analysis_section",
            title="Financial Analysis",
            summary=(
                "Core financial metrics are rendered below as citation-backed values derived from extracted documents "
                "and deterministic calculations."
            ),
            bullet_points=[
                "Every material financial value is drillable to source page and excerpt.",
                f"Reporting period: {financial.reporting_period}",
                "Derived ratios preserve their underlying source citations.",
            ],
            citations=financial_citations,
            retrieval_diagnostics=[],
            attributed_values=financial_values,
            confidence=section_confidence_scores["financial_analysis_section"],
        )
        if covenant is None:
            covenant_section = self._section(
                section_id="covenant_section",
                title="Covenant Compliance",
                summary=(
                    "Covenant compliance was not executed because no credit agreement or compliance certificate "
                    "was uploaded for this deal."
                ),
                bullet_points=[
                    "No covenant threshold claims are included in this memo.",
                    "Upload a credit agreement or compliance certificate to enable citation-backed covenant testing.",
                ],
                citations=[],
                retrieval_diagnostics=[],
                attributed_values=[],
                confidence=section_confidence_scores["covenant_section"],
            )
        else:
            covenant_section = self._section(
                section_id="covenant_section",
                title="Covenant Compliance",
                summary="Covenant testing executed against extracted agreement evidence and traceable financial metrics.",
                bullet_points=[
                    f"{result.covenant_id}: {result.status.value}"
                    for result in covenant.covenant_results
                ],
                citations=covenant_citations,
                retrieval_diagnostics=covenant_retrieval,
                attributed_values=covenant_values,
                confidence=section_confidence_scores["covenant_section"],
            )
        industry_section = self._section(
            section_id="industry_risk_section",
            title="Industry Risk",
            summary=f"Sector {industry.sector} analyzed from retrieved document evidence.",
            bullet_points=self._industry_bullet_points(industry),
            citations=industry_citations,
            retrieval_diagnostics=industry_retrieval,
            attributed_values=[],
            confidence=section_confidence_scores["industry_risk_section"],
        )
        key_risks = deduplicate_preserve_order(
            [
                *workflow.warnings,
                *critic.inconsistencies,
                *[issue.description for issue in critic.issues_detected],
                *[
                    f"{signal.category}: {signal.severity.value} severity signal from retrieved evidence."
                    for signal in industry.risk_signals
                    if signal.severity.value in {"HIGH", "CRITICAL"}
                ],
            ]
        ) or ["No material deterministic inconsistencies were identified."]
        key_risks_section = self._section(
            section_id="key_risks_section",
            title="Key Risks",
            summary="Key risks reflect critic findings, any covenant coverage gaps, and industry signal severity.",
            bullet_points=key_risks,
            citations=critic_citations or industry_citations or covenant_citations,
            retrieval_diagnostics=key_risks_retrieval,
            attributed_values=[],
            confidence=section_confidence_scores["key_risks_section"],
        )
        covenant_mitigant_bullets = (
            [
                f"{result.covenant_id} status is {result.status.value}."
                for result in covenant.covenant_results
                if result.status == CovenantStatus.COMPLIANT
            ]
            if covenant is not None
            else ["No covenant-derived mitigant is shown because no covenant source document was uploaded."]
        )
        mitigants_section = self._section(
            section_id="mitigants_section",
            title="Mitigants",
            summary="Mitigants emphasize liquidity support, compliant covenant posture where available, and traceable evidence lineage.",
            bullet_points=deduplicate_preserve_order(
                [
                    "Liquidity support is shown below with drillable source evidence.",
                    *covenant_mitigant_bullets,
                    "Evidence lineage is visible through section citations and retrieval diagnostics.",
                ]
            ),
            citations=financial_citations + [citation for citation in covenant_citations if citation.citation_id not in {item.citation_id for item in financial_citations}],
            retrieval_diagnostics=[],
            attributed_values=mitigant_values,
            confidence=section_confidence_scores["mitigants_section"],
        )

        payload_model = CreditMemoPayload(
            memo_id=memo_id,
            deal_summary=deal_summary,
            borrower_overview=borrower_overview,
            financial_analysis_section=financial_section,
            covenant_section=covenant_section,
            industry_risk_section=industry_section,
            key_risks_section=key_risks_section,
            mitigants_section=mitigants_section,
            recommendation=self._recommendation(critic, workflow.warnings),
            risk_rating_recommendation="UNRATED",
            citations=top_level_citations,
            skipped_analyses=self._skipped_analyses(covenant),
            section_confidence_scores=section_confidence_scores,
        )
        now = utc_now()
        return StoredMemoRecord(
            memo_id=memo_id,
            workflow_id=workflow.workflow_id,
            deal_id=deal.deal_id,
            borrower_id=deal.borrower_id,
            source_document_ids=list(deal.registered_document_ids),
            status=MemoStatus.DRAFT,
            payload=payload_model,
            placeholder_output=False,
            created_at=now,
            updated_at=now,
        )

    def _artifact_citations(
        self,
        artifact: StoredExtractedOutputRecord | None,
        *,
        artifact_type: str,
        allow_empty: bool = False,
    ) -> list[MemoCitation]:
        if artifact is None:
            raise ExtractionError(f"Required artifact '{artifact_type}' is missing; memo assembly cannot continue.")
        citations = [self._to_memo_citation(citation) for citation in artifact.citations]
        if not citations and not allow_empty:
            raise ExtractionError(
                f"Artifact '{artifact_type}' contains no supporting citations; memo assembly cannot continue."
            )
        return citations

    def _deduplicated_memo_citations(
        self,
        extracted_outputs: list[StoredExtractedOutputRecord],
        *,
        limit: int,
    ) -> list[MemoCitation]:
        seen: set[str] = set()
        citations: list[MemoCitation] = []
        for artifact in extracted_outputs:
            for citation in artifact.citations:
                if citation.citation_id in seen:
                    continue
                seen.add(citation.citation_id)
                citations.append(self._to_memo_citation(citation))
                if len(citations) >= limit:
                    return citations
        return citations

    def _to_memo_citation(self, citation: StoredArtifactCitation) -> MemoCitation:
        return MemoCitation(
            citation_id=citation.citation_id,
            document_id=citation.document_id,
            section_id=citation.section_id,
            page_number=citation.page_number,
            excerpt=citation.excerpt,
            file_name=citation.file_name,
            extraction_method=citation.extraction_method,
            ocr_used=citation.ocr_used,
            confidence=citation.confidence,
        )

    def _section(
        self,
        *,
        section_id: str,
        title: str,
        summary: str,
        bullet_points: list[str],
        citations: list[MemoCitation],
        retrieval_diagnostics: list[MemoRetrievalDiagnostic],
        attributed_values: list[MemoAttributedValue],
        confidence: float,
    ) -> MemoSection:
        """Create a memo section."""

        return MemoSection(
            section_id=section_id,
            title=title,
            summary=summary,
            bullet_points=bullet_points,
            citations=citations,
            retrieval_diagnostics=retrieval_diagnostics,
            attributed_values=attributed_values,
            confidence_score=round(confidence, 4),
        )

    def _recommendation(self, critic, workflow_warnings: list[str]) -> str:
        """Return a recommendation statement based on critic findings."""

        if critic and critic.issues_detected:
            return "Analyst review required before any credit decision. Quality review findings remain open."
        if workflow_warnings:
            return (
                "Proceed to analyst review with explicit evidence limits. "
                "Certain analyses were skipped because required source documents were not uploaded."
            )
        return "Proceed to analyst review. The current package contains citation-backed financial and covenant evidence."

    def _skipped_analyses(self, covenant) -> list[MemoSkippedAnalysis]:
        """Return structured skipped-analysis records for partial underwriting packages."""

        if covenant is not None:
            return []
        return [
            MemoSkippedAnalysis(
                analysis_id="covenant_compliance",
                analysis_label="Covenant compliance",
                reason="No credit agreement or compliance certificate was uploaded for this deal.",
                required_document_types=["credit_agreement", "compliance_certificate"],
                blocking=False,
                call_to_action=(
                    "Upload a credit agreement or compliance certificate to complete covenant analysis."
                ),
            )
        ]

    def _required_agent_confidence(self, scores: dict[str, float], agent_name: str) -> float:
        if agent_name not in scores:
            raise ExtractionError(
                f"Agent confidence for '{agent_name}' is missing. Memo assembly stopped instead of defaulting confidence."
            )
        return scores[agent_name]

    def _required_retrieval_diagnostics(
        self,
        diagnostics: list[MemoRetrievalDiagnostic],
        *,
        section_id: str,
        agent_names: set[str],
    ) -> list[MemoRetrievalDiagnostic]:
        section_diagnostics = [item for item in diagnostics if item.agent_name in agent_names]
        if not section_diagnostics:
            raise ExtractionError(
                f"Memo section '{section_id}' requires visible retrieval diagnostics, but none were persisted."
            )
        if not any(item.hit_count > 0 for item in section_diagnostics):
            raise ExtractionError(
                f"Memo section '{section_id}' requires live retrieval hits, but all retrieval diagnostics reported zero evidence."
            )
        return section_diagnostics

    def _required_payload(self, payload, *, artifact_type: str):
        if payload is None:
            raise ExtractionError(
                f"Required payload '{artifact_type}' is missing; memo assembly cannot continue."
            )
        return payload

    def _citation_lookup(self, extracted_outputs: list[StoredExtractedOutputRecord]) -> dict[str, MemoCitation]:
        lookup: dict[str, MemoCitation] = {}
        for artifact in extracted_outputs:
            for citation in artifact.citations:
                lookup[citation.citation_id] = self._to_memo_citation(citation)
        return lookup

    def _financial_attributed_values(
        self,
        financial,
        citation_lookup: dict[str, MemoCitation],
    ) -> list[MemoAttributedValue]:
        return [
            self._attributed_value(
                value_id="financial_analysis_section:revenue",
                label="Revenue",
                value=self._format_numeric_value(financial.revenue.value, financial.revenue.unit),
                supporting_text="Extracted reported revenue for the requested reporting period.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.revenue.calculation_trace.source_citations,
                    context="financial_analysis_section revenue",
                ),
            ),
            self._attributed_value(
                value_id="financial_analysis_section:ebitda",
                label="EBITDA",
                value=self._format_numeric_value(financial.ebitda.value, financial.ebitda.unit),
                supporting_text="Extracted EBITDA grounded in the uploaded financial package.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.ebitda.calculation_trace.source_citations,
                    context="financial_analysis_section ebitda",
                ),
            ),
            self._attributed_value(
                value_id="financial_analysis_section:total_debt",
                label="Total Debt",
                value=self._format_numeric_value(financial.total_debt.value, financial.total_debt.unit),
                supporting_text="Document-backed debt balance used in downstream leverage calculations.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.total_debt.calculation_trace.source_citations,
                    context="financial_analysis_section total_debt",
                ),
            ),
            self._attributed_value(
                value_id="financial_analysis_section:leverage_ratio",
                label="Leverage Ratio",
                value=self._format_numeric_value(financial.leverage_ratio.value, financial.leverage_ratio.unit),
                supporting_text="Calculated from total debt divided by EBITDA using cited inputs.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.leverage_ratio.calculation_trace.source_citations,
                    context="financial_analysis_section leverage_ratio",
                ),
            ),
            self._attributed_value(
                value_id="financial_analysis_section:dscr",
                label="DSCR",
                value=self._format_numeric_value(financial.dscr.value, financial.dscr.unit),
                supporting_text="Calculated from EBITDA over interest expense plus scheduled principal using cited inputs.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.dscr.calculation_trace.source_citations,
                    context="financial_analysis_section dscr",
                ),
            ),
            self._attributed_value(
                value_id="financial_analysis_section:liquidity",
                label="Liquidity",
                value=self._format_numeric_value(financial.liquidity.value, financial.liquidity.unit),
                supporting_text="Available liquidity extracted from the uploaded borrower documents.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.liquidity.calculation_trace.source_citations,
                    context="financial_analysis_section liquidity",
                ),
            ),
        ]

    def _covenant_attributed_values(
        self,
        covenant,
        citation_lookup: dict[str, MemoCitation],
    ) -> list[MemoAttributedValue]:
        definitions_by_id = {definition.covenant_id: definition for definition in covenant.covenant_definitions}
        attributed_values: list[MemoAttributedValue] = []
        for result in covenant.covenant_results:
            definition = definitions_by_id.get(result.covenant_id)
            if definition is None:
                raise ExtractionError(
                    f"Covenant result '{result.covenant_id}' is missing a matching covenant definition."
                )
            supporting_trace_citations = self._supporting_trace_citations(result)
            label_prefix = result.covenant_id.replace("_", " ").title()
            attributed_values.append(
                self._attributed_value(
                    value_id=f"covenant_section:{result.covenant_id}:current_value",
                    label=f"{label_prefix} Current Value",
                    value=self._format_numeric_value(result.current_value, "x"),
                    supporting_text=f"Current measured covenant value with status {result.status.value}.",
                    citations=self._required_citations(
                        citation_lookup,
                        supporting_trace_citations,
                        context=f"covenant_section {result.covenant_id} current_value",
                    ),
                )
            )
            attributed_values.append(
                self._attributed_value(
                    value_id=f"covenant_section:{result.covenant_id}:threshold",
                    label=f"{label_prefix} Threshold",
                    value=definition.threshold_definition,
                    supporting_text="Threshold language extracted directly from covenant source documents.",
                    citations=self._required_citations(
                        citation_lookup,
                        definition.source_citations,
                        context=f"covenant_section {result.covenant_id} threshold",
                    ),
                )
            )
            if result.headroom_pct is not None:
                attributed_values.append(
                    self._attributed_value(
                        value_id=f"covenant_section:{result.covenant_id}:headroom",
                        label=f"{label_prefix} Headroom",
                        value=self._format_numeric_value(result.headroom_pct, "%"),
                        supporting_text="Calculated headroom using the cited threshold and current-value inputs.",
                        citations=self._required_citations(
                            citation_lookup,
                            supporting_trace_citations,
                            context=f"covenant_section {result.covenant_id} headroom",
                        ),
                    )
                )
        return attributed_values

    def _mitigant_attributed_values(
        self,
        financial,
        covenant,
        citation_lookup: dict[str, MemoCitation],
    ) -> list[MemoAttributedValue]:
        attributed_values = [
            self._attributed_value(
                value_id="mitigants_section:liquidity",
                label="Liquidity",
                value=self._format_numeric_value(financial.liquidity.value, financial.liquidity.unit),
                supporting_text="Liquidity remains the primary cited mitigant in the uploaded financial package.",
                citations=self._required_citations(
                    citation_lookup,
                    financial.liquidity.calculation_trace.source_citations,
                    context="mitigants_section liquidity",
                ),
            )
        ]
        if covenant is None:
            return attributed_values
        for result in covenant.covenant_results:
            if result.status != CovenantStatus.COMPLIANT or result.headroom_pct is None:
                continue
            attributed_values.append(
                self._attributed_value(
                    value_id=f"mitigants_section:{result.covenant_id}:headroom",
                    label=f"{result.covenant_id.replace('_', ' ').title()} Headroom",
                    value=self._format_numeric_value(result.headroom_pct, "%"),
                    supporting_text="Compliant covenant headroom preserved as a cited mitigant.",
                    citations=self._required_citations(
                        citation_lookup,
                        self._supporting_trace_citations(result),
                        context=f"mitigants_section {result.covenant_id} headroom",
                    ),
                )
            )
        return attributed_values

    def _supporting_trace_citations(self, covenant_result) -> list[str]:
        if not covenant_result.calculation_traces:
            raise ExtractionError(
                f"Covenant result '{covenant_result.covenant_id}' is missing calculation traces."
            )
        trace_citations = list(covenant_result.calculation_traces[0].source_citations)
        if trace_citations:
            return trace_citations
        if covenant_result.supporting_evidence:
            return list(covenant_result.supporting_evidence)
        raise ExtractionError(
            f"Covenant result '{covenant_result.covenant_id}' lacks citation-backed calculation evidence."
        )

    def _required_citations(
        self,
        citation_lookup: dict[str, MemoCitation],
        citation_ids: list[str],
        *,
        context: str,
    ) -> list[MemoCitation]:
        normalized_ids = deduplicate_preserve_order(citation_ids)
        if not normalized_ids:
            raise ExtractionError(f"Memo value '{context}' has no citation identifiers and cannot be rendered.")
        missing = [citation_id for citation_id in normalized_ids if citation_id not in citation_lookup]
        if missing:
            raise ExtractionError(
                f"Memo value '{context}' references missing citations {missing}; memo assembly cannot continue."
            )
        return [citation_lookup[citation_id] for citation_id in normalized_ids]

    def _attributed_value(
        self,
        *,
        value_id: str,
        label: str,
        value: str,
        supporting_text: str | None,
        citations: list[MemoCitation],
    ) -> MemoAttributedValue:
        return MemoAttributedValue(
            value_id=value_id,
            label=label,
            value=value,
            supporting_text=supporting_text,
            citations=citations,
        )

    def _format_numeric_value(self, value: float | None, unit: str) -> str:
        if value is None:
            raise ExtractionError("A required memo value resolved to None and cannot be rendered.")
        if unit in {"x", "%"}:
            return f"{value:.2f}{unit}"
        return f"{value:.2f} {unit}"

    def _contains_numeric_content(self, value: str) -> bool:
        return any(character.isdigit() for character in value)

    def _industry_bullet_points(self, industry) -> list[str]:
        signals = [
            f"{signal.category.title()} signal: {signal.severity.value} severity with {signal.trend.value} trend."
            for signal in industry.risk_signals
        ]
        positioning = [
            self._normalize_display_text(statement)
            for statement in industry.relative_positioning
            if statement and not self._contains_numeric_content(statement)
        ]
        bullet_points = deduplicate_preserve_order([*signals, *positioning])[:5]
        return bullet_points or ["No industry risk signals available."]

    def _normalize_display_text(self, value: str) -> str:
        collapsed = re.sub(r"\s+", " ", value).strip()
        collapsed = re.sub(r"([,.;:)\]])([A-Za-z$])", r"\1 \2", collapsed)
        collapsed = re.sub(r"([a-z])([A-Z])", r"\1 \2", collapsed)
        if len(collapsed) > 220:
            return f"{collapsed[:217].rstrip()}..."
        return collapsed

    def _require_attributed_values(
        self,
        attributed_values: list[MemoAttributedValue],
        *,
        section_id: str,
    ) -> list[MemoAttributedValue]:
        if not attributed_values:
            raise ExtractionError(
                f"Memo section '{section_id}' produced zero citation-backed values and cannot be rendered."
            )
        return attributed_values
