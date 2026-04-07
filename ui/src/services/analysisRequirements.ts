import type { CreditMemoPayload, DocumentType, MemoSkippedAnalysis } from "./types";

export const COVENANT_ANALYSIS_DOCUMENT_TYPES: DocumentType[] = [
  "credit_agreement",
  "compliance_certificate",
];

function buildCovenantSkippedAnalysis(reason?: string): MemoSkippedAnalysis {
  return {
    analysis_id: "covenant_compliance",
    analysis_label: "Covenant compliance",
    reason: reason ?? "No credit agreement or compliance certificate was uploaded for this deal.",
    required_document_types: [...COVENANT_ANALYSIS_DOCUMENT_TYPES],
    blocking: false,
    call_to_action: "Upload a credit agreement or compliance certificate to complete covenant analysis.",
  };
}

export function buildPreSubmissionSkippedAnalyses(input: {
  existingDocumentTypes?: DocumentType[];
  stagedDocumentTypes?: DocumentType[];
}): MemoSkippedAnalysis[] {
  const availableDocumentTypes = new Set([
    ...(input.existingDocumentTypes ?? []),
    ...(input.stagedDocumentTypes ?? []),
  ]);

  if (COVENANT_ANALYSIS_DOCUMENT_TYPES.some((documentType) => availableDocumentTypes.has(documentType))) {
    return [];
  }

  return [
    buildCovenantSkippedAnalysis(
      "No credit agreement or compliance certificate is currently in scope for this submission.",
    ),
  ];
}

export function deriveMemoSkippedAnalyses(payload: CreditMemoPayload): MemoSkippedAnalysis[] {
  if (Array.isArray(payload.skipped_analyses) && payload.skipped_analyses.length > 0) {
    return payload.skipped_analyses;
  }

  const covenantSummary = payload.covenant_section.summary.toLowerCase();
  if (
    payload.covenant_section.citations.length === 0 &&
    /no credit agreement or compliance certificate/.test(covenantSummary)
  ) {
    return [buildCovenantSkippedAnalysis()];
  }

  return [];
}
