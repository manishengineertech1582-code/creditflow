import type {
  AnalystActionResponse,
  CriticAssessmentPayload,
  DealIntakeResponse,
  DocumentUploadResponse,
  HealthResponse,
  MemoCitation,
  MemoSkippedAnalysis,
  MemoRetrievalResponse,
  MemoSection,
  UnderwritingRunResponse,
  VersionResponse,
} from "../../src/services/types";

const sampleCitation: MemoCitation = {
  citation_id: "cite::doc_api_001::financial_snapshot::1",
  document_id: "doc_api_001",
  section_id: "financial_snapshot",
  page_number: 4,
  excerpt: "Revenue 200.0 EBITDA 62.5 Total Debt 200.0",
  file_name: "credit_agreement.pdf",
  extraction_method: "pdfplumber",
  confidence: 0.95,
};

function makeSection(sectionId: string, title: string, summary: string): MemoSection {
  return {
    section_id: sectionId,
    title,
    summary,
    bullet_points: [`${title} bullet 1`, `${title} bullet 2`],
    citations: [sampleCitation],
    retrieval_diagnostics: [],
    attributed_values: [],
    confidence_score: 0.82,
  };
}

export const sampleCriticAssessment: CriticAssessmentPayload = {
  issues_detected: [
    {
      issue_id: "critic_issue_001",
      category: "inconsistency",
      severity: "MODERATE",
      description: "Leverage language should explicitly note covenant headroom.",
      affected_fields: ["covenant_section", "financial_analysis_section"],
      citations: [sampleCitation.citation_id],
    },
  ],
  inconsistencies: ["Financial summary omits covenant headroom commentary."],
  hallucination_flags: [],
  policy_violations: [],
  overall_confidence_adjustment: -0.08,
};

export const sampleDealIntakeResponse: DealIntakeResponse = {
  deal_id: "deal_001",
  borrower_id: "borrower_001",
  deal_name: "Acme Senior Secured Term Loan",
  status: "READY_FOR_UNDERWRITING",
  source_documents: [],
  received_at: "2026-03-27T12:00:00Z",
};

export const sampleUnderwritingRunResponse: UnderwritingRunResponse = {
  workflow_id: "workflow_001",
  deal_id: "deal_001",
  borrower_id: "borrower_001",
  status: "COMPLETED",
  memo_id: "memo_001",
  orchestration: {
    workflow_id: "workflow_001",
    steps: [
      {
        step_id: "step_financial",
        sequence: 1,
        agent_name: "financial_analyst",
        objective: "Extract financial metrics.",
        dependencies: [],
        required_tools: ["document_parser_tool", "financial_calculator_tool"],
        expected_output_artifacts: ["financial_metrics"],
      },
    ],
    required_artifacts: ["credit_memo"],
    next_action: "analyst_review",
  },
  memo: {
    memo_id: "memo_001",
    deal_summary: makeSection("deal_summary", "Deal Summary", "Senior secured term loan for Acme."),
    borrower_overview: makeSection("borrower_overview", "Borrower Overview", "Acme Corp is a commercial services issuer."),
    financial_analysis_section: makeSection("financial_analysis", "Financial Analysis", "Leverage remains within the development threshold."),
    covenant_section: makeSection("covenant_section", "Covenant Analysis", "Maximum leverage covenant remains compliant."),
    industry_risk_section: makeSection("industry_risk", "Industry Risk", "Commercial Services demand is stable."),
    key_risks_section: makeSection("key_risks", "Key Risks", "Concentration risk remains relevant."),
    mitigants_section: makeSection("mitigants", "Mitigants", "Strong liquidity offsets near-term pressure."),
    recommendation: "Proceed to analyst review. The current package contains citation-backed financial and covenant evidence.",
    risk_rating_recommendation: "UNRATED",
    citations: [sampleCitation],
    skipped_analyses: [],
    section_confidence_scores: {
      deal_summary: 0.82,
      borrower_overview: 0.8,
      financial_analysis: 0.84,
      covenant_section: 0.79,
      industry_risk: 0.77,
      key_risks: 0.76,
      mitigants: 0.8,
    },
  },
  critic_assessment: sampleCriticAssessment,
  placeholder_output: false,
  warnings: [],
  created_at: "2026-03-27T12:01:00Z",
  completed_at: "2026-03-27T12:01:02Z",
};

export const sampleMemoRetrievalResponse: MemoRetrievalResponse = {
  memo_id: sampleUnderwritingRunResponse.memo_id,
  workflow_id: sampleUnderwritingRunResponse.workflow_id,
  deal_id: sampleUnderwritingRunResponse.deal_id,
  borrower_id: sampleUnderwritingRunResponse.borrower_id,
  status: "DRAFT",
  payload: sampleUnderwritingRunResponse.memo,
  critic_assessment: sampleCriticAssessment,
  analyst_actions: [],
  placeholder_output: false,
  created_at: "2026-03-27T12:01:02Z",
};

export const sampleSkippedCovenantAnalysis: MemoSkippedAnalysis = {
  analysis_id: "covenant_compliance",
  analysis_label: "Covenant compliance",
  reason: "No credit agreement or compliance certificate was uploaded for this deal.",
  required_document_types: ["credit_agreement", "compliance_certificate"],
  blocking: false,
  call_to_action: "Upload a credit agreement or compliance certificate to complete covenant analysis.",
};

export const sampleAnalystActionResponse: AnalystActionResponse = {
  action_id: "action_001",
  memo_id: "memo_001",
  workflow_id: "workflow_001",
  deal_id: "deal_001",
  actor_id: "analyst_001",
  actor_name: "Pilot Analyst",
  actor_roles: ["analyst"],
  decision: "ACCEPT",
  subject_type: "MEMO",
  subject_id: null,
  rationale: "Memo approved after evidence review.",
  edited_payload: {},
  created_at: "2026-03-27T12:10:00Z",
};

export const sampleDocumentUploadResponse: DocumentUploadResponse = {
  deal_id: "deal_001",
  borrower_id: "borrower_001",
  document_id: "doc_uploaded_001",
  uploaded_object_id: "upload_001",
  normalized_source_document: {
    document_id: "doc_uploaded_001",
    document_type: "credit_agreement",
    document_version: "v1",
    file_name: "credit_agreement.txt",
    section_refs: ["financial_snapshot"],
    page_refs: [1],
    extensions: {
      company_name: "Acme Corp",
      filing_date: "2026-03-27",
    },
  },
};

export const sampleHealthResponse: HealthResponse = {
  status: "ok",
  application_name: "CreditFlow Intelligence Platform",
  environment: "local",
  api_version: "v1",
  application_version: "0.4.0",
  storage_backend: "in_memory",
  timestamp: "2026-03-27T12:00:00Z",
  request_id: "http_001",
  dependencies: {
    storage: "ok",
    ingestion: "ok",
    retrieval: "ok",
  },
};

export const sampleVersionResponse: VersionResponse = {
  application_name: "CreditFlow Intelligence Platform",
  environment: "local",
  application_version: "0.4.0",
  api_version: "v1",
  schema_version: "v1",
};
