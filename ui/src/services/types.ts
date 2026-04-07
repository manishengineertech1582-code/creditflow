export type DocumentType =
  | "audited_financials"
  | "management_presentation"
  | "credit_agreement"
  | "compliance_certificate"
  | "market_report"
  | "internal_memo"
  | "other";

export type WorkflowStatus = "CREATED" | "RUNNING" | "COMPLETED" | "FAILED";
export type MemoStatus = "DRAFT" | "FINAL";
export type ActorRole = "analyst" | "admin" | "viewer" | "system";
export type AnalystDecision = "ACCEPT" | "EDIT" | "REJECT";
export type AnalystSubjectType = "MEMO" | "MEMO_SECTION" | "CRITIC_FINDING";
export type ApiErrorCode =
  | "VALIDATION_ERROR"
  | "NOT_FOUND"
  | "CONFLICT"
  | "UNAUTHORIZED"
  | "FORBIDDEN"
  | "RATE_LIMITED"
  | "CONFIGURATION_ERROR"
  | "STORAGE_ERROR"
  | "INTERNAL_ERROR";
export type RiskSeverity = "LOW" | "MODERATE" | "HIGH" | "CRITICAL";

export interface ApiErrorDetail {
  field?: string | null;
  message: string;
  error_type?: string | null;
}

export interface ApiErrorResponse {
  error_code: ApiErrorCode;
  message: string;
  request_id?: string | null;
  trace_id?: string | null;
  details: ApiErrorDetail[];
}

export interface SourceDocumentRef {
  document_id: string;
  document_type: DocumentType;
  document_version: string;
  file_name: string;
  section_refs: string[];
  page_refs: number[];
  extensions: Record<string, unknown>;
}

export interface MemoCitation {
  citation_id: string;
  document_id: string;
  section_id?: string | null;
  page_number?: number | null;
  excerpt: string;
  file_name?: string | null;
  extraction_method?: string | null;
  ocr_used?: boolean | null;
  confidence?: number | null;
}

export interface MemoRetrievalDiagnostic {
  agent_name: string;
  query: string;
  hit_count: number;
  source_document_ids: string[];
  page_coverage: number[];
  top_hits: MemoCitation[];
}

export interface MemoAttributedValue {
  value_id: string;
  label: string;
  value: string;
  supporting_text?: string | null;
  citations: MemoCitation[];
}

export interface MemoSkippedAnalysis {
  analysis_id: string;
  analysis_label: string;
  reason: string;
  required_document_types: DocumentType[];
  blocking: boolean;
  call_to_action: string;
}

export interface MemoSection {
  section_id: string;
  title: string;
  summary: string;
  bullet_points: string[];
  citations: MemoCitation[];
  retrieval_diagnostics: MemoRetrievalDiagnostic[];
  attributed_values: MemoAttributedValue[];
  confidence_score: number;
}

export interface CreditMemoPayload {
  memo_id: string;
  deal_summary: MemoSection;
  borrower_overview: MemoSection;
  financial_analysis_section: MemoSection;
  covenant_section: MemoSection;
  industry_risk_section: MemoSection;
  key_risks_section: MemoSection;
  mitigants_section: MemoSection;
  recommendation: string;
  risk_rating_recommendation: string;
  citations: MemoCitation[];
  skipped_analyses: MemoSkippedAnalysis[];
  section_confidence_scores: Record<string, number>;
}

export interface CriticIssue {
  issue_id: string;
  category: string;
  severity: RiskSeverity;
  description: string;
  affected_fields: string[];
  citations: string[];
}

export interface CriticAssessmentPayload {
  issues_detected: CriticIssue[];
  inconsistencies: string[];
  hallucination_flags: string[];
  policy_violations: string[];
  overall_confidence_adjustment: number;
}

export interface AnalystActionRequest {
  decision: AnalystDecision;
  subject_type: AnalystSubjectType;
  subject_id?: string | null;
  rationale?: string | null;
  edited_payload: Record<string, unknown>;
}

export interface AnalystActionResponse {
  action_id: string;
  memo_id: string;
  workflow_id: string;
  deal_id: string;
  actor_id: string;
  actor_name: string;
  actor_roles: ActorRole[];
  decision: AnalystDecision;
  subject_type: AnalystSubjectType;
  subject_id?: string | null;
  rationale?: string | null;
  edited_payload: Record<string, unknown>;
  created_at: string;
}

export interface OrchestrationDependency {
  dependency_id: string;
  required_artifact: string;
  producer_agent?: string | null;
  required: boolean;
}

export interface OrchestrationStep {
  step_id: string;
  sequence: number;
  agent_name: string;
  objective: string;
  dependencies: OrchestrationDependency[];
  required_tools: string[];
  expected_output_artifacts: string[];
}

export interface OrchestrationPayload {
  workflow_id: string;
  steps: OrchestrationStep[];
  required_artifacts: string[];
  next_action: string;
}

export interface HealthResponse {
  status: string;
  application_name: string;
  environment: string;
  api_version: string;
  application_version: string;
  storage_backend: string;
  timestamp: string;
  request_id?: string | null;
  dependencies: Record<string, string>;
}

export interface VersionResponse {
  application_name: string;
  environment: string;
  application_version: string;
  api_version: string;
  schema_version: string;
}

export interface DealIntakeRequest {
  deal_id?: string | null;
  borrower_id: string;
  deal_name: string;
  source_documents: SourceDocumentRef[];
  submitted_by?: string | null;
  external_reference?: string | null;
  extensions: Record<string, unknown>;
}

export interface DealIntakeResponse {
  deal_id: string;
  borrower_id: string;
  deal_name: string;
  status: string;
  source_documents: SourceDocumentRef[];
  received_at: string;
}

export interface DocumentUploadRequest {
  deal_id: string;
  document_type: DocumentType;
  document_version: string;
  document_file: File;
  company_name?: string | null;
  filing_date?: string | null;
  sector?: string | null;
  geography?: string | null;
}

export interface DocumentUploadResponse {
  deal_id: string;
  borrower_id: string;
  document_id: string;
  uploaded_object_id: string;
  normalized_source_document: SourceDocumentRef;
}

export interface UnderwritingRunRequest {
  deal_id: string;
  requested_agents?: string[];
  requested_outputs?: string[];
  force_rerun?: boolean;
}

export interface UnderwritingRunResponse {
  workflow_id: string;
  deal_id: string;
  borrower_id: string;
  status: WorkflowStatus;
  memo_id: string;
  orchestration: OrchestrationPayload;
  memo: CreditMemoPayload;
  critic_assessment?: CriticAssessmentPayload | null;
  placeholder_output: boolean;
  warnings: string[];
  created_at: string;
  completed_at: string;
}

export interface MemoRetrievalResponse {
  memo_id: string;
  workflow_id: string;
  deal_id: string;
  borrower_id: string;
  status: MemoStatus;
  payload: CreditMemoPayload;
  critic_assessment?: CriticAssessmentPayload | null;
  analyst_actions: AnalystActionResponse[];
  placeholder_output: boolean;
  created_at: string;
}

export interface UnderwritingSubmissionInput {
  borrowerId: string;
  dealName: string;
  companyName: string;
  documentType: DocumentType;
  documentVersion: string;
  filingDate: string;
  sector: string;
  geography: string;
  currency: string;
  reportingPeriod: string;
  measurementDate: string;
  financialText: string;
  covenantText: string;
  industryText: string;
}

export interface ClientSessionContext {
  authTokenPresent: boolean;
  tenantId: string | null;
  actorLabel: string;
}
