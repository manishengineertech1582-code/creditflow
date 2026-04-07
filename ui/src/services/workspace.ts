import type {
  AnalystActionResponse,
  DealIntakeResponse,
  MemoSkippedAnalysis,
  DocumentUploadResponse,
  MemoRetrievalResponse,
  UnderwritingRunResponse,
  WorkflowStatus,
} from "./types";
import {
  formatAnalystDecision,
  formatDocumentTypeList,
  formatRiskRating,
  formatSubjectLabel,
} from "./presentation";

const WORKSPACE_STORAGE_KEY = "creditflow:workspace:v3";
const WORKSPACE_UPDATE_EVENT = "creditflow:workspace-updated";
const MAX_ACTIVITY_ITEMS = 24;

export type WatchStatus = "Stable" | "Monitor" | "Watch";

export interface PortfolioBorrowerSeed {
  borrowerId: string;
  companyName: string;
  sponsorName: string;
  sector: string;
  geography: string;
  facilityLabel: string;
  exposureUsdMm: number;
  internalRiskRating: string;
  watchStatus: WatchStatus;
  leverageRatio: number;
  dscr: number;
  liquidityUsdMm: number;
  covenantHeadroomPct: number;
  baselineDocumentCount: number;
  latestReviewDate: string;
}

export interface WorkspaceRunRecord {
  workflowId: string;
  memoId: string;
  dealId: string;
  borrowerId: string;
  companyName: string;
  dealName: string;
  status: WorkflowStatus;
  recommendation: string;
  riskRatingRecommendation: string;
  criticIssueCount: number;
  createdAt: string;
  completedAt: string;
}

export interface WorkspaceDocumentRecord {
  documentId: string;
  uploadedObjectId: string;
  dealId: string;
  borrowerId: string;
  companyName: string;
  fileName: string;
  documentType: string;
  documentVersion: string;
  filingDate?: string | null;
  uploadedAt: string;
}

export interface WorkspaceMemoRecord {
  memoId: string;
  workflowId: string;
  dealId: string;
  borrowerId: string;
  createdAt: string;
  riskRatingRecommendation: string;
  recommendation: string;
  criticIssueCount: number;
  placeholderOutput: boolean;
  analystActions: AnalystActionResponse[];
}

export interface WorkspaceActivityRecord {
  activityId: string;
  kind: "RUN" | "UPLOAD" | "ACTION" | "NOTICE";
  borrowerId: string;
  companyName: string;
  title: string;
  description: string;
  timestamp: string;
  tone: "neutral" | "positive" | "warning";
  route?: string | null;
}

export interface WorkspaceBorrowerProfile {
  borrowerId: string;
  companyName: string;
  sector: string;
  geography: string;
}

export interface WorkspaceState {
  version: number;
  selectedBorrowerId: string | null;
  lastMemoId: string | null;
  lastDealId: string | null;
  borrowerProfiles: Record<string, WorkspaceBorrowerProfile>;
  recentRuns: WorkspaceRunRecord[];
  recentDocuments: WorkspaceDocumentRecord[];
  memos: WorkspaceMemoRecord[];
  activity: WorkspaceActivityRecord[];
}

export interface PortfolioBorrowerView extends PortfolioBorrowerSeed {
  latestDealId: string | null;
  latestMemoId: string | null;
  latestWorkflowId: string | null;
  latestRunStatus: WorkflowStatus | null;
  latestRunAt: string | null;
  latestRecommendation: string | null;
  latestRiskRating: string;
  latestCriticIssueCount: number;
  latestActionDecision: string | null;
  latestActionAt: string | null;
  documentCount: number;
}

export interface BorrowerWorkspaceView {
  borrower: PortfolioBorrowerView;
  recentRuns: WorkspaceRunRecord[];
  recentDocuments: WorkspaceDocumentRecord[];
  recentActions: AnalystActionResponse[];
  latestMemo: WorkspaceMemoRecord | null;
}

export interface DashboardMetrics {
  totalExposureUsdMm: number;
  activeBorrowers: number;
  watchlistCount: number;
  monitoredDocuments: number;
  completedRuns: number;
  criticEscalations: number;
}

export type WorkspaceAlertSeverity = "LOW" | "MODERATE" | "HIGH";

export interface WorkspaceAlertRecord {
  alertId: string;
  borrowerId: string;
  companyName: string;
  alertType: "WATCHLIST" | "CRITIC" | "ANALYST_REJECTION";
  severity: WorkspaceAlertSeverity;
  summary: string;
  timestamp: string;
  route: string;
}

export const PORTFOLIO_SEED: PortfolioBorrowerSeed[] = [
  {
    borrowerId: "borrower_ui_001",
    companyName: "Acme Corp",
    sponsorName: "North Ridge Capital",
    sector: "Commercial Services",
    geography: "United States",
    facilityLabel: "Senior Secured Term Loan B",
    exposureUsdMm: 185,
    internalRiskRating: "BB-",
    watchStatus: "Monitor",
    leverageRatio: 3.2,
    dscr: 1.9,
    liquidityUsdMm: 42,
    covenantHeadroomPct: 18,
    baselineDocumentCount: 5,
    latestReviewDate: "2026-03-24T14:10:00Z",
  },
  {
    borrowerId: "borrower_ui_002",
    companyName: "Beacon Distribution Holdings",
    sponsorName: "Stone Harbor Partners",
    sector: "Distribution",
    geography: "North America",
    facilityLabel: "ABL + First Lien Term Loan",
    exposureUsdMm: 132,
    internalRiskRating: "B+",
    watchStatus: "Watch",
    leverageRatio: 4.6,
    dscr: 1.3,
    liquidityUsdMm: 21,
    covenantHeadroomPct: 8,
    baselineDocumentCount: 4,
    latestReviewDate: "2026-03-20T09:00:00Z",
  },
  {
    borrowerId: "borrower_ui_003",
    companyName: "Meridian Health Services",
    sponsorName: "Evergreen Strategic Capital",
    sector: "Healthcare Services",
    geography: "United States",
    facilityLabel: "Unitranche Facility",
    exposureUsdMm: 210,
    internalRiskRating: "BB",
    watchStatus: "Stable",
    leverageRatio: 2.8,
    dscr: 2.4,
    liquidityUsdMm: 58,
    covenantHeadroomPct: 26,
    baselineDocumentCount: 6,
    latestReviewDate: "2026-03-18T11:20:00Z",
  },
  {
    borrowerId: "borrower_ui_004",
    companyName: "Northwind Logistics",
    sponsorName: "Crescent Point Equity",
    sector: "Transportation",
    geography: "Europe",
    facilityLabel: "Senior Secured Notes + RCF",
    exposureUsdMm: 96,
    internalRiskRating: "B",
    watchStatus: "Watch",
    leverageRatio: 5.1,
    dscr: 1.2,
    liquidityUsdMm: 15,
    covenantHeadroomPct: 5,
    baselineDocumentCount: 3,
    latestReviewDate: "2026-03-16T17:45:00Z",
  },
  {
    borrowerId: "borrower_ui_005",
    companyName: "Solstice Packaging Group",
    sponsorName: "Helios Private Capital",
    sector: "Packaging",
    geography: "United States",
    facilityLabel: "First Lien Term Loan",
    exposureUsdMm: 148,
    internalRiskRating: "BB",
    watchStatus: "Monitor",
    leverageRatio: 3.5,
    dscr: 1.7,
    liquidityUsdMm: 34,
    covenantHeadroomPct: 14,
    baselineDocumentCount: 4,
    latestReviewDate: "2026-03-21T08:30:00Z",
  },
];

const EMPTY_WORKSPACE_STATE: WorkspaceState = {
  version: 3,
  selectedBorrowerId: PORTFOLIO_SEED[0]?.borrowerId ?? null,
  lastMemoId: null,
  lastDealId: null,
  borrowerProfiles: {},
  recentRuns: [],
  recentDocuments: [],
  memos: [],
  activity: [],
};

function hasStorage(): boolean {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

function newWorkspaceId(prefix: string): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}_${crypto.randomUUID()}`;
  }
  return `${prefix}_${Date.now()}`;
}

function sortByTimestampDescending<T extends { timestamp?: string; createdAt?: string; completedAt?: string }>(
  values: T[],
): T[] {
  return [...values].sort((left, right) => {
    const leftValue = left.timestamp ?? left.completedAt ?? left.createdAt ?? "";
    const rightValue = right.timestamp ?? right.completedAt ?? right.createdAt ?? "";
    return rightValue.localeCompare(leftValue);
  });
}

function sortDocumentsByUploadedAt(values: WorkspaceDocumentRecord[]): WorkspaceDocumentRecord[] {
  return [...values].sort((left, right) => right.uploadedAt.localeCompare(left.uploadedAt));
}

function writeWorkspaceState(nextState: WorkspaceState): WorkspaceState {
  if (hasStorage()) {
    window.localStorage.setItem(WORKSPACE_STORAGE_KEY, JSON.stringify(nextState));
    window.localStorage.setItem("creditflow:lastMemoId", nextState.lastMemoId ?? "");
    window.localStorage.setItem("creditflow:lastDealId", nextState.lastDealId ?? "");
    window.dispatchEvent(new Event(WORKSPACE_UPDATE_EVENT));
  }
  return nextState;
}

function updateWorkspaceState(
  updater: (current: WorkspaceState) => WorkspaceState,
): WorkspaceState {
  const current = readWorkspaceState();
  return writeWorkspaceState(updater(current));
}

function mergeBorrowerProfiles(
  current: Record<string, WorkspaceBorrowerProfile>,
  nextProfile: WorkspaceBorrowerProfile,
): Record<string, WorkspaceBorrowerProfile> {
  return {
    ...current,
    [nextProfile.borrowerId]: {
      ...current[nextProfile.borrowerId],
      ...nextProfile,
    },
  };
}

function upsertByKey<T>(items: T[], key: keyof T, value: T): T[] {
  const filtered = items.filter((item) => item[key] !== value[key]);
  return [value, ...filtered];
}

function recordActivity(
  current: WorkspaceState,
  activity: WorkspaceActivityRecord,
): WorkspaceActivityRecord[] {
  return sortByTimestampDescending(
    upsertByKey(current.activity, "activityId", activity),
  ).slice(0, MAX_ACTIVITY_ITEMS);
}

export function readWorkspaceState(): WorkspaceState {
  if (!hasStorage()) {
    return { ...EMPTY_WORKSPACE_STATE };
  }

  const raw = window.localStorage.getItem(WORKSPACE_STORAGE_KEY);
  if (!raw) {
    return { ...EMPTY_WORKSPACE_STATE };
  }

  try {
    const parsed = JSON.parse(raw) as Partial<WorkspaceState>;
    return {
      ...EMPTY_WORKSPACE_STATE,
      ...parsed,
      borrowerProfiles:
        parsed.borrowerProfiles && typeof parsed.borrowerProfiles === "object"
          ? parsed.borrowerProfiles
          : {},
      recentRuns: Array.isArray(parsed.recentRuns) ? parsed.recentRuns : [],
      recentDocuments: Array.isArray(parsed.recentDocuments) ? parsed.recentDocuments : [],
      memos: Array.isArray(parsed.memos) ? parsed.memos : [],
      activity: Array.isArray(parsed.activity) ? parsed.activity : [],
    };
  } catch {
    return { ...EMPTY_WORKSPACE_STATE };
  }
}

export function subscribeToWorkspaceUpdates(callback: () => void): () => void {
  if (typeof window === "undefined") {
    return () => undefined;
  }

  const handler = (): void => callback();
  window.addEventListener(WORKSPACE_UPDATE_EVENT, handler);
  window.addEventListener("storage", handler);
  return () => {
    window.removeEventListener(WORKSPACE_UPDATE_EVENT, handler);
    window.removeEventListener("storage", handler);
  };
}

export function selectBorrower(borrowerId: string): void {
  updateWorkspaceState((current) => ({
    ...current,
    selectedBorrowerId: borrowerId,
  }));
}

export function recordVisitedMemo(memoId: string): void {
  updateWorkspaceState((current) => ({
    ...current,
    lastMemoId: memoId,
  }));
}

export function invalidateMemoReference(memoId: string): void {
  updateWorkspaceState((current) => {
    const memoRoute = `/memos/${memoId}`;
    const recentRuns = sortByTimestampDescending(
      current.recentRuns.filter((run) => run.memoId !== memoId),
    );
    const memos = sortByTimestampDescending(
      current.memos.filter((memo) => memo.memoId !== memoId),
    );
    const nextLastMemoId =
      current.lastMemoId === memoId ? memos[0]?.memoId ?? recentRuns[0]?.memoId ?? null : current.lastMemoId;
    const nextLastDealId =
      current.lastDealId && !recentRuns.some((run) => run.dealId === current.lastDealId)
        ? recentRuns[0]?.dealId ?? null
        : current.lastDealId;

    return {
      ...current,
      lastMemoId: nextLastMemoId,
      lastDealId: nextLastDealId,
      recentRuns,
      memos,
      activity: current.activity.filter((activity) => activity.route !== memoRoute),
    };
  });
}

export function recordDealSnapshot(response: DealIntakeResponse): void {
  updateWorkspaceState((current) => ({
    ...current,
    lastDealId: response.deal_id,
  }));
}

export function recordRunResult(
  response: UnderwritingRunResponse,
  context: {
    companyName: string;
    dealName: string;
    sector: string;
    geography: string;
  },
): void {
  updateWorkspaceState((current) => {
    const runRecord: WorkspaceRunRecord = {
      workflowId: response.workflow_id,
      memoId: response.memo_id,
      dealId: response.deal_id,
      borrowerId: response.borrower_id,
      companyName: context.companyName,
      dealName: context.dealName,
      status: response.status,
      recommendation: response.memo.recommendation,
      riskRatingRecommendation: response.memo.risk_rating_recommendation,
      criticIssueCount: response.critic_assessment?.issues_detected.length ?? 0,
      createdAt: response.created_at,
      completedAt: response.completed_at,
    };

    return {
      ...current,
      selectedBorrowerId: response.borrower_id,
      lastMemoId: response.memo_id,
      lastDealId: response.deal_id,
      borrowerProfiles: mergeBorrowerProfiles(current.borrowerProfiles, {
        borrowerId: response.borrower_id,
        companyName: context.companyName,
        sector: context.sector,
        geography: context.geography,
      }),
      recentRuns: sortByTimestampDescending(
        upsertByKey(current.recentRuns, "workflowId", runRecord),
      ),
      activity: recordActivity(current, {
        activityId: newWorkspaceId("activity_run"),
        kind: "RUN",
        borrowerId: response.borrower_id,
        companyName: context.companyName,
        title: `Credit memo issued for ${context.companyName}`,
        description: `${formatRiskRating(response.memo.risk_rating_recommendation)} view with ${runRecord.criticIssueCount} quality review finding(s).`,
        timestamp: response.completed_at,
        tone: response.status === "COMPLETED" ? "positive" : "warning",
        route: `/memos/${response.memo_id}`,
      }),
    };
  });
}

export function recordUploadedDocuments(
  uploads: DocumentUploadResponse[],
  context: {
    borrowerId: string;
    companyName: string;
    sector: string;
    geography: string;
  },
): void {
  if (uploads.length === 0) {
    return;
  }

  updateWorkspaceState((current) => {
    let nextState = current;
    for (const upload of uploads) {
      const documentRecord: WorkspaceDocumentRecord = {
        documentId: upload.document_id,
        uploadedObjectId: upload.uploaded_object_id,
        dealId: upload.deal_id,
        borrowerId: upload.borrower_id,
        companyName: context.companyName,
        fileName: upload.normalized_source_document.file_name,
        documentType: upload.normalized_source_document.document_type,
        documentVersion: upload.normalized_source_document.document_version,
        filingDate:
          typeof upload.normalized_source_document.extensions.filing_date === "string"
            ? upload.normalized_source_document.extensions.filing_date
            : null,
        uploadedAt: new Date().toISOString(),
      };

      nextState = {
        ...nextState,
        borrowerProfiles: mergeBorrowerProfiles(nextState.borrowerProfiles, {
          borrowerId: upload.borrower_id,
          companyName: context.companyName,
          sector: context.sector,
          geography: context.geography,
        }),
        recentDocuments: sortDocumentsByUploadedAt(
          upsertByKey(nextState.recentDocuments, "documentId", documentRecord),
        ),
        activity: recordActivity(nextState, {
          activityId: newWorkspaceId("activity_upload"),
          kind: "UPLOAD",
          borrowerId: upload.borrower_id,
          companyName: context.companyName,
          title: `Source document registered for ${context.companyName}`,
          description: `${documentRecord.fileName} captured as ${documentRecord.documentType}.`,
          timestamp: documentRecord.uploadedAt,
          tone: "neutral",
          route: `/borrowers/${upload.borrower_id}`,
        }),
      };
    }
    return nextState;
  });
}

export function recordSubmissionWarning(
  analyses: MemoSkippedAnalysis[],
  context: {
    borrowerId: string;
    companyName: string;
    route?: string;
  },
): void {
  if (analyses.length === 0) {
    return;
  }

  const timestamp = new Date().toISOString();
  const description = analyses
    .map((analysis) => {
      return `${analysis.analysis_label} will be skipped. Required documents: ${formatDocumentTypeList(analysis.required_document_types)}. ${analysis.call_to_action}`;
    })
    .join(" ");

  updateWorkspaceState((current) => ({
    ...current,
    activity: recordActivity(current, {
      activityId: newWorkspaceId("activity_notice"),
      kind: "NOTICE",
      borrowerId: context.borrowerId,
      companyName: context.companyName,
      title: `Submission warning recorded for ${context.companyName}`,
      description,
      timestamp,
      tone: "warning",
      route: context.route ?? `/underwriting?borrowerId=${context.borrowerId}`,
    }),
  }));
}

export function recordMemoSnapshot(response: MemoRetrievalResponse): void {
  updateWorkspaceState((current) => {
    const memoRecord: WorkspaceMemoRecord = {
      memoId: response.memo_id,
      workflowId: response.workflow_id,
      dealId: response.deal_id,
      borrowerId: response.borrower_id,
      createdAt: response.created_at,
      riskRatingRecommendation: response.payload.risk_rating_recommendation,
      recommendation: response.payload.recommendation,
      criticIssueCount: response.critic_assessment?.issues_detected.length ?? 0,
      placeholderOutput: response.placeholder_output,
      analystActions: response.analyst_actions,
    };

    return {
      ...current,
      lastMemoId: response.memo_id,
      memos: sortByTimestampDescending(upsertByKey(current.memos, "memoId", memoRecord)),
    };
  });
}

export function recordAnalystAction(
  action: AnalystActionResponse,
  context: {
    borrowerId: string;
    companyName: string;
    route?: string;
  },
): void {
  updateWorkspaceState((current) => ({
    ...current,
      activity: recordActivity(current, {
        activityId: newWorkspaceId("activity_action"),
        kind: "ACTION",
        borrowerId: context.borrowerId,
        companyName: context.companyName,
        title: `${formatAnalystDecision(action.decision)} review decision recorded for ${context.companyName}`,
        description:
          action.subject_type === "MEMO"
          ? "Memo-level analyst decision recorded in the review log."
          : `Section-level analyst decision recorded for ${formatSubjectLabel(action.subject_id ?? action.subject_type)}.`,
        timestamp: action.created_at,
        tone: action.decision === "REJECT" ? "warning" : "positive",
        route: context.route ?? `/memos/${action.memo_id}`,
    }),
  }));
}

export function getPortfolioBorrowers(): PortfolioBorrowerView[] {
  const state = readWorkspaceState();
  const seedByBorrowerId = new Map(PORTFOLIO_SEED.map((seed) => [seed.borrowerId, seed]));
  const profileByBorrowerId = state.borrowerProfiles;
  const knownBorrowerIds = new Set<string>([
    ...PORTFOLIO_SEED.map((seed) => seed.borrowerId),
    ...Object.keys(profileByBorrowerId),
    ...state.recentRuns.map((run) => run.borrowerId),
    ...state.recentDocuments.map((document) => document.borrowerId),
    ...state.memos.map((memo) => memo.borrowerId),
  ]);

  const rows: PortfolioBorrowerView[] = [];
  for (const borrowerId of knownBorrowerIds) {
    const borrowerProfile = profileByBorrowerId[borrowerId];
    const recentRuns = state.recentRuns.filter((run) => run.borrowerId === borrowerId);
    const latestRun = sortByTimestampDescending(recentRuns)[0] ?? null;
    const recentDocuments = state.recentDocuments.filter((document) => document.borrowerId === borrowerId);
    const latestMemo = sortByTimestampDescending(
      state.memos.filter((memo) => memo.borrowerId === borrowerId),
    )[0] ?? null;
    const latestAction = sortByTimestampDescending(
      (latestMemo?.analystActions ?? []).map((action) => ({
        ...action,
        timestamp: action.created_at,
      })),
    )[0] ?? null;
    const seed = seedByBorrowerId.get(borrowerId) ?? {
      borrowerId,
      companyName:
        borrowerProfile?.companyName ??
        latestRun?.companyName ??
        recentDocuments[0]?.companyName ??
        borrowerId,
      sponsorName: "Direct upload",
      sector: borrowerProfile?.sector ?? "Unknown",
      geography: borrowerProfile?.geography ?? "Unknown",
      facilityLabel: latestRun?.dealName ?? "Custom underwriting case",
      exposureUsdMm: 0,
      internalRiskRating: "Pending Review",
      watchStatus: "Monitor" as WatchStatus,
      leverageRatio: 0,
      dscr: 0,
      liquidityUsdMm: 0,
      covenantHeadroomPct: 0,
      baselineDocumentCount: 0,
      latestReviewDate: new Date(0).toISOString(),
    };

    rows.push({
      ...seed,
      latestDealId: latestRun?.dealId ?? latestMemo?.dealId ?? null,
      latestMemoId: latestMemo?.memoId ?? latestRun?.memoId ?? null,
      latestWorkflowId: latestRun?.workflowId ?? latestMemo?.workflowId ?? null,
      latestRunStatus: latestRun?.status ?? null,
      latestRunAt: latestRun?.completedAt ?? latestRun?.createdAt ?? null,
      latestRecommendation: latestMemo?.recommendation ?? latestRun?.recommendation ?? null,
      latestRiskRating:
        latestMemo?.riskRatingRecommendation ??
        latestRun?.riskRatingRecommendation ??
        seed.internalRiskRating,
      latestCriticIssueCount: latestMemo?.criticIssueCount ?? latestRun?.criticIssueCount ?? 0,
      latestActionDecision: latestAction?.decision ?? null,
      latestActionAt: latestAction?.created_at ?? null,
      documentCount: seed.baselineDocumentCount + recentDocuments.length,
    });
  }

  return rows.sort((left, right) => right.exposureUsdMm - left.exposureUsdMm);
}

export function getBorrowerWorkspaceView(borrowerId: string): BorrowerWorkspaceView | null {
  const borrower = getPortfolioBorrowers().find((item) => item.borrowerId === borrowerId);
  if (!borrower) {
    return null;
  }

  const state = readWorkspaceState();
  const recentRuns = sortByTimestampDescending(
    state.recentRuns.filter((run) => run.borrowerId === borrowerId),
  ).slice(0, 6);
  const recentDocuments = sortDocumentsByUploadedAt(
    state.recentDocuments.filter((document) => document.borrowerId === borrowerId),
  ).slice(0, 8);
  const latestMemo = sortByTimestampDescending(
    state.memos.filter((memo) => memo.borrowerId === borrowerId),
  )[0] ?? null;
  const recentActions = sortByTimestampDescending(
    (latestMemo?.analystActions ?? []).map((action) => ({
      ...action,
      timestamp: action.created_at,
    })),
  )
    .slice(0, 6)
    .map(({ timestamp: _timestamp, ...action }) => action);

  return {
    borrower,
    recentRuns,
    recentDocuments,
    recentActions,
    latestMemo,
  };
}

export function getDashboardMetrics(): DashboardMetrics {
  const borrowers = getPortfolioBorrowers();
  const state = readWorkspaceState();
  return {
    totalExposureUsdMm: borrowers.reduce((sum, borrower) => sum + borrower.exposureUsdMm, 0),
    activeBorrowers: borrowers.length,
    watchlistCount: borrowers.filter((borrower) => borrower.watchStatus !== "Stable").length,
    monitoredDocuments: borrowers.reduce((sum, borrower) => sum + borrower.documentCount, 0),
    completedRuns: state.recentRuns.filter((run) => run.status === "COMPLETED").length,
    criticEscalations: borrowers.filter((borrower) => borrower.latestCriticIssueCount > 0).length,
  };
}

export function getRecentActivity(limit = 8): WorkspaceActivityRecord[] {
  return sortByTimestampDescending(readWorkspaceState().activity).slice(0, limit);
}

export function getWorkspaceRuns(limit = 24): WorkspaceRunRecord[] {
  return sortByTimestampDescending(readWorkspaceState().recentRuns).slice(0, limit);
}

export function getWorkspaceDocuments(limit = 32): WorkspaceDocumentRecord[] {
  return sortDocumentsByUploadedAt(readWorkspaceState().recentDocuments).slice(0, limit);
}

export function getWorkspaceAlerts(limit = 16): WorkspaceAlertRecord[] {
  const alerts: WorkspaceAlertRecord[] = [];

  for (const borrower of getPortfolioBorrowers()) {
    if (borrower.latestActionDecision === "REJECT") {
      alerts.push({
        alertId: `alert_reject_${borrower.borrowerId}`,
        borrowerId: borrower.borrowerId,
        companyName: borrower.companyName,
        alertType: "ANALYST_REJECTION",
        severity: "HIGH",
        summary: `Latest memo review is in rejected state and needs escalation.`,
        timestamp: borrower.latestActionAt ?? borrower.latestRunAt ?? borrower.latestReviewDate,
        route: borrower.latestMemoId ? `/memos/${borrower.latestMemoId}` : `/borrowers/${borrower.borrowerId}`,
      });
    }

    if (borrower.latestCriticIssueCount > 0) {
      alerts.push({
        alertId: `alert_critic_${borrower.borrowerId}`,
        borrowerId: borrower.borrowerId,
        companyName: borrower.companyName,
        alertType: "CRITIC",
        severity: borrower.latestCriticIssueCount > 1 ? "HIGH" : "MODERATE",
        summary: `${borrower.latestCriticIssueCount} quality review finding(s) remain open on the latest memo.`,
        timestamp: borrower.latestRunAt ?? borrower.latestReviewDate,
        route: borrower.latestMemoId ? `/memos/${borrower.latestMemoId}` : `/borrowers/${borrower.borrowerId}`,
      });
    }

    if (borrower.watchStatus !== "Stable") {
      alerts.push({
        alertId: `alert_watch_${borrower.borrowerId}`,
        borrowerId: borrower.borrowerId,
        companyName: borrower.companyName,
        alertType: "WATCHLIST",
        severity: borrower.watchStatus === "Watch" ? "HIGH" : "MODERATE",
        summary: `${borrower.watchStatus} status with ${formatRiskRating(borrower.latestRiskRating)} internal rating.`,
        timestamp: borrower.latestRunAt ?? borrower.latestReviewDate,
        route: `/borrowers/${borrower.borrowerId}`,
      });
    }
  }

  return sortByTimestampDescending(alerts).slice(0, limit);
}

export function getSelectedBorrowerId(): string | null {
  return readWorkspaceState().selectedBorrowerId;
}

export function createDemoDocumentFiles(borrower: PortfolioBorrowerSeed): File[] {
  return [
    new File(
      [
        `${borrower.companyName} Credit Agreement\n`,
        `Maximum leverage ${borrower.leverageRatio.toFixed(2)}\n`,
        `Minimum DSCR ${borrower.dscr.toFixed(2)}\n`,
        `Liquidity ${borrower.liquidityUsdMm.toFixed(1)}\n`,
        `Sponsor ${borrower.sponsorName}\n`,
      ],
      `${borrower.companyName.toLowerCase().replace(/\s+/g, "_")}_credit_agreement.txt`,
      { type: "text/plain" },
    ),
    new File(
      [
        `${borrower.companyName} Quarterly Performance\n`,
        `Revenue 200.0 EBITDA 62.5 Total Debt ${(borrower.leverageRatio * 62.5).toFixed(1)}\n`,
        `Interest Expense 10.0 Scheduled Principal 10.0 Liquidity ${borrower.liquidityUsdMm.toFixed(1)}\n`,
        `Sector ${borrower.sector}\n`,
      ],
      `${borrower.companyName.toLowerCase().replace(/\s+/g, "_")}_quarterly_performance.txt`,
      { type: "text/plain" },
    ),
  ];
}
