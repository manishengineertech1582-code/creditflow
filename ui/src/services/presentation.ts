import type { AnalystDecision, DocumentType } from "./types";

export function cx(...values: Array<string | false | null | undefined>): string {
  return values.filter(Boolean).join(" ");
}

export function formatCurrencyMillions(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value * 1_000_000);
}

export function formatCompactCurrencyMillions(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value * 1_000_000);
}

export function formatEvidenceExcerpt(value: string | null | undefined): string {
  if (!value) {
    return "Evidence excerpt unavailable.";
  }

  return value
    .replace(/[_\r\n\t]+/g, " ")
    .replace(/\s+/g, " ")
    .replace(/([,.;:)\]])([A-Za-z$])/g, "$1 $2")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .trim();
}

export function formatEvidenceLocation(
  sectionId: string | null | undefined,
  pageNumber: number | null | undefined,
): string {
  if (typeof pageNumber === "number" && Number.isFinite(pageNumber)) {
    return `Page ${pageNumber} excerpt`;
  }

  if (!sectionId) {
    return "Overall memo";
  }

  const pageMatch = sectionId.match(/(?:^|[_:])page[_:](\d+)/i);
  if (pageMatch) {
    return `Page ${pageMatch[1]} excerpt`;
  }

  return titleCase(sectionId.replace(/[_:]+/g, " "));
}

export function formatCitationIdentifier(value: string): string {
  if (value.length <= 52) {
    return value;
  }

  return `${value.slice(0, 24)}...${value.slice(-18)}`;
}

export function formatTraceSummary(traceCount: number): string {
  return traceCount > 0 ? `${traceCount} retrieval trace(s)` : "extraction-backed";
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return "Not available";
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "N/A";
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

export function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function titleCase(value: string): string {
  return value.replace(/\b\w/g, (match) => match.toUpperCase());
}

export function formatRiskRating(value: string | null | undefined): string {
  if (!value) {
    return "Analyst Review Pending";
  }

  if (["NR-DEV", "UNRATED", "PENDING_ANALYST_RATING"].includes(value.trim().toUpperCase())) {
    return "Analyst Review Pending";
  }

  return value;
}

export function formatRecommendationText(value: string | null | undefined): string {
  if (!value) {
    return "Recommendation is not yet available for this credit package.";
  }

  const trimmed = value.trim();

  if (/^Development placeholder recommendation:/i.test(trimmed)) {
    return "Proceed to analyst review with the current evidence package.";
  }

  if (/critic findings and document-backed evidence before any credit decision/i.test(trimmed)) {
    return "Route this credit package to analyst review with quality review findings and supporting evidence before any final credit decision.";
  }

  if (/no material local consistency breaks detected/i.test(trimmed)) {
    return "Proceed to analyst review. No material consistency exceptions were identified in the current package.";
  }

  return trimmed
    .replace(/^Development placeholder only\.\s*/i, "")
    .replace(/^Development placeholder recommendation:\s*/i, "")
    .replace(/\bcritic finding\(s\)\b/gi, "quality review finding(s)");
}

const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  audited_financials: "Audited financials",
  management_presentation: "Management presentation",
  credit_agreement: "Credit agreement",
  compliance_certificate: "Compliance certificate",
  market_report: "Market report",
  internal_memo: "Internal memo",
  other: "Other",
};

export function formatDocumentTypeLabel(value: DocumentType): string {
  return DOCUMENT_TYPE_LABELS[value] ?? titleCase(value.replace(/_/g, " "));
}

export function formatDocumentTypeList(values: DocumentType[]): string {
  const labels = [...new Set(values.map((value) => formatDocumentTypeLabel(value)))];
  if (labels.length === 0) {
    return "No document requirement recorded";
  }
  if (labels.length === 1) {
    return labels[0];
  }
  if (labels.length === 2) {
    return `${labels[0]} or ${labels[1]}`;
  }
  return `${labels.slice(0, -1).join(", ")}, or ${labels[labels.length - 1]}`;
}

export function formatSkippedAnalysisImpact(blocking: boolean): string {
  return blocking ? "Blocking for completion" : "Optional for preliminary review";
}

export function formatWorkflowMemoState(
  workflowId: string,
  placeholderOutput: boolean,
): string {
  return placeholderOutput
    ? `Workflow ${workflowId} | Warning: degraded evidence path in use`
    : `Workflow ${workflowId} | Citation-backed memo available for review`;
}

export function formatAnalystDecision(decision: AnalystDecision | string): string {
  if (decision === "ACCEPT") {
    return "Accepted";
  }
  if (decision === "EDIT") {
    return "Edits Requested";
  }
  if (decision === "REJECT") {
    return "Rejected";
  }
  return decision;
}

export function formatAnalystDecisionWithActor(
  decision: AnalystDecision | string,
  actorName: string,
): string {
  return `${formatAnalystDecision(decision)} by ${actorName}`;
}

export function formatSubjectLabel(subjectId: string | null | undefined): string {
  if (!subjectId) {
    return "Full Memo Review";
  }

  return titleCase(subjectId.replace(/_section$/i, "").replace(/_/g, " "));
}

export function formatActivityTitle(value: string): string {
  return value
    .replace(/^Underwriting completed for /i, "Credit memo issued for ")
    .replace(/^Document uploaded for /i, "Source document registered for ")
    .replace(/^ACCEPT recorded for /i, "Accepted review decision recorded for ")
    .replace(/^EDIT recorded for /i, "Edits requested for ")
    .replace(/^REJECT recorded for /i, "Rejected review decision recorded for ");
}

export function formatActivityDescription(value: string): string {
  return formatRecommendationText(
    value
      .replace(/\bNR-DEV\b/g, "Analyst Review Pending")
      .replace(/Analyst Review Pending recommendation/gi, "Analyst Review Pending view")
      .replace(/critic finding\(s\)/gi, "quality review finding(s)")
      .replace(/Memo-level analyst decision persisted\./i, "Memo-level analyst decision recorded in the review log.")
      .replace(/^Review action stored for (.+)\.$/i, (_match, subject: string) => {
        return `Section-level analyst decision recorded for ${formatSubjectLabel(subject)}.`;
      }),
  );
}
