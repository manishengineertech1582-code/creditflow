import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { BorrowerSummaryHeader } from "../../components/BorrowerSummaryHeader";
import { RecentActivityPanel } from "../../components/RecentActivityPanel";
import { SkippedAnalysisList } from "../../components/SkippedAnalysisList";
import { StatusBanner } from "../../components/StatusBanner";
import { UploadDropzone, type PendingUploadFile } from "../../components/UploadDropzone";
import { useUnderwritingRun, type UnderwritingSubmissionResult } from "../../hooks/useUnderwritingRun";
import type { CreditFlowApiClient } from "../../services/api";
import { buildPreSubmissionSkippedAnalyses } from "../../services/analysisRequirements";
import type {
  DealIntakeResponse,
  DocumentType,
  UnderwritingRunResponse,
} from "../../services/types";
import {
  formatDateTime,
  formatRecommendationText,
  formatRiskRating,
} from "../../services/presentation";
import {
  PORTFOLIO_SEED,
  createDemoDocumentFiles,
  getBorrowerWorkspaceView,
  getPortfolioBorrowers,
  type PortfolioBorrowerView,
  getRecentActivity,
  recordDealSnapshot,
  recordRunResult,
  recordSubmissionWarning,
  recordUploadedDocuments,
  selectBorrower,
  subscribeToWorkspaceUpdates,
} from "../../services/workspace";

interface UnderwritingRunPageProps {
  client: CreditFlowApiClient;
  onCompleted?: (result: UnderwritingRunResponse) => void;
}

interface RunFormState {
  borrowerId: string;
  companyName: string;
  dealName: string;
  sector: string;
  geography: string;
  currency: string;
  reportingPeriod: string;
  measurementDate: string;
  forceRerun: boolean;
}

function createDraftId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}`;
}

function createPendingUploadFiles(
  files: File[],
  defaults: { documentType: DocumentType; documentVersion: string; filingDate: string },
): PendingUploadFile[] {
  return files.map((file) => ({
    draftId: createDraftId(),
    file,
    documentType: defaults.documentType,
    documentVersion: defaults.documentVersion,
    filingDate: defaults.filingDate,
  }));
}

function buildDefaultState(borrowerId: string): RunFormState {
  const borrower =
    getPortfolioBorrowers().find((item) => item.borrowerId === borrowerId) ??
    PORTFOLIO_SEED.find((item) => item.borrowerId === borrowerId) ??
    getPortfolioBorrowers()[0] ??
    PORTFOLIO_SEED[0];
  const borrowerWorkspace = getBorrowerWorkspaceView(borrower.borrowerId);
  const seededBorrower = PORTFOLIO_SEED.find((item) => item.borrowerId === borrower.borrowerId) ?? null;
  return {
    borrowerId: borrower.borrowerId,
    companyName: borrower.companyName,
    dealName:
      borrowerWorkspace?.recentRuns[0]?.dealName ??
      (seededBorrower
        ? `${seededBorrower.companyName} ${seededBorrower.facilityLabel}`
        : borrower.facilityLabel),
    sector: borrower.sector,
    geography: borrower.geography,
    currency: "USD",
    reportingPeriod: "LTM",
    measurementDate: "2026-03-27",
    forceRerun: false,
  };
}

function createCustomBorrowerId(companyName: string): string {
  const normalized = companyName
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
  return normalized ? `borrower_custom_${normalized}` : "borrower_custom_draft";
}

function buildTransientBorrower(formState: RunFormState, borrowerWorkspace: ReturnType<typeof getBorrowerWorkspaceView>): PortfolioBorrowerView {
  return {
    borrowerId: formState.borrowerId,
    companyName: formState.companyName || "New borrower",
    sponsorName: "Direct upload",
    sector: formState.sector || "Unknown",
    geography: formState.geography || "Unknown",
    facilityLabel: formState.dealName || "Custom underwriting case",
    exposureUsdMm: 0,
    internalRiskRating: "Pending Review",
    watchStatus: "Monitor",
    leverageRatio: 0,
    dscr: 0,
    liquidityUsdMm: 0,
    covenantHeadroomPct: 0,
    baselineDocumentCount: 0,
    latestReviewDate: borrowerWorkspace?.borrower.latestRunAt ?? new Date(0).toISOString(),
    latestDealId: borrowerWorkspace?.borrower.latestDealId ?? null,
    latestMemoId: borrowerWorkspace?.borrower.latestMemoId ?? null,
    latestWorkflowId: borrowerWorkspace?.borrower.latestWorkflowId ?? null,
    latestRunStatus: borrowerWorkspace?.borrower.latestRunStatus ?? null,
    latestRunAt: borrowerWorkspace?.borrower.latestRunAt ?? null,
    latestRecommendation: borrowerWorkspace?.borrower.latestRecommendation ?? null,
    latestRiskRating: borrowerWorkspace?.borrower.latestRiskRating ?? "Pending Review",
    latestCriticIssueCount: borrowerWorkspace?.borrower.latestCriticIssueCount ?? 0,
    latestActionDecision: borrowerWorkspace?.borrower.latestActionDecision ?? null,
    latestActionAt: borrowerWorkspace?.borrower.latestActionAt ?? null,
    documentCount: borrowerWorkspace?.borrower.documentCount ?? 0,
  };
}

export function UnderwritingRunPage({
  client,
  onCompleted,
}: UnderwritingRunPageProps): JSX.Element {
  const [searchParams] = useSearchParams();
  const initialBorrowerId = searchParams.get("borrowerId") ?? PORTFOLIO_SEED[0]?.borrowerId ?? "borrower_ui_001";
  const [formState, setFormState] = useState<RunFormState>(() => buildDefaultState(initialBorrowerId));
  const [pendingFiles, setPendingFiles] = useState<PendingUploadFile[]>([]);
  const [documentDefaults, setDocumentDefaults] = useState<{
    documentType: DocumentType;
    documentVersion: string;
    filingDate: string;
  }>({
    documentType: "credit_agreement",
    documentVersion: "v1",
    filingDate: "2026-03-27",
  });
  const [workspaceTick, setWorkspaceTick] = useState<number>(0);
  const [validatedExistingDeal, setValidatedExistingDeal] = useState<DealIntakeResponse | null>(null);
  const [validatedExistingDealId, setValidatedExistingDealId] = useState<string | null>(null);
  const { status, result, errorMessage, submitRun, reset } = useUnderwritingRun(client);

  useEffect(() => {
    const unsubscribe = subscribeToWorkspaceUpdates(() => {
      setWorkspaceTick((current) => current + 1);
    });
    return unsubscribe;
  }, []);

  useEffect(() => {
    setFormState(buildDefaultState(initialBorrowerId));
    selectBorrower(initialBorrowerId);
  }, [initialBorrowerId]);

  // Validate the stored latestDealId against the backend on mount and borrower change.
  // If the deal no longer exists (stale after a server restart), clear it so the next
  // submit creates a fresh deal instead of failing with a phantom deal_id 404.
  const latestDealIdFromWorkspace = getBorrowerWorkspaceView(formState.borrowerId)?.borrower.latestDealId ?? null;
  useEffect(() => {
    if (!latestDealIdFromWorkspace) {
      setValidatedExistingDeal(null);
      setValidatedExistingDealId(null);
      return;
    }
    let cancelled = false;
    client
      .getDeal(latestDealIdFromWorkspace)
      .then((deal) => {
        if (!cancelled) {
          setValidatedExistingDeal(deal);
          setValidatedExistingDealId(latestDealIdFromWorkspace);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setValidatedExistingDeal(null);
          setValidatedExistingDealId(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [latestDealIdFromWorkspace, client]);

  const borrowers = getPortfolioBorrowers();
  const borrowerWorkspace = getBorrowerWorkspaceView(formState.borrowerId);
  const borrower =
    borrowers.find((item) => item.borrowerId === formState.borrowerId) ??
    buildTransientBorrower(formState, borrowerWorkspace);
  const borrowerOptions = borrowers.some((item) => item.borrowerId === formState.borrowerId)
    ? borrowers
    : [borrower, ...borrowers];
  const recentActivity = getRecentActivity(6).filter((item) => item.borrowerId === formState.borrowerId);
  const sessionContext = client.getSessionContext();
  const existingDealDocumentTypes = formState.forceRerun
    ? []
    : (validatedExistingDeal?.source_documents ?? []).map((document) => document.document_type);
  const preSubmissionSkippedAnalyses = buildPreSubmissionSkippedAnalyses({
    existingDocumentTypes: existingDealDocumentTypes,
    stagedDocumentTypes: pendingFiles.map((file) => file.documentType),
  });
  const shouldShowPreSubmissionWarning =
    preSubmissionSkippedAnalyses.length > 0 && (pendingFiles.length > 0 || validatedExistingDealId !== null);
  const isSubmitting =
    status === "creating_deal" || status === "uploading_documents" || status === "running_underwriting";

  const handleBorrowerChange = (borrowerId: string): void => {
    setFormState(buildDefaultState(borrowerId));
    selectBorrower(borrowerId);
    setValidatedExistingDeal(null);
    setValidatedExistingDealId(null);
    reset();
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    if (!borrower) {
      return;
    }

    if (shouldShowPreSubmissionWarning) {
      recordSubmissionWarning(preSubmissionSkippedAnalyses, {
        borrowerId: formState.borrowerId,
        companyName: formState.companyName,
        route: `/underwriting?borrowerId=${formState.borrowerId}`,
      });
    }

    const submissionResult = await submitRun({
      existingDealId: formState.forceRerun ? null : validatedExistingDealId,
      intakePayload: {
        borrower_id: formState.borrowerId,
        deal_name: formState.dealName,
        source_documents: [],
        submitted_by: "ui-analyst",
        extensions: {
          sector: formState.sector,
          geography: formState.geography,
          currency: formState.currency,
          reporting_period: formState.reportingPeriod,
          measurement_date: formState.measurementDate,
          company_name: formState.companyName,
        },
      },
      uploadPayloads: pendingFiles.map((file) => ({
        document_type: file.documentType,
        document_version: file.documentVersion,
        filing_date: file.filingDate,
        company_name: formState.companyName,
        sector: formState.sector,
        geography: formState.geography,
        document_file: file.file,
      })),
      runPayload: {
        ...(formState.forceRerun ? { force_rerun: true } : {}),
      },
    });

    if (!submissionResult) {
      return;
    }

    if (submissionResult.intakeResult) {
      recordDealSnapshot(submissionResult.intakeResult);
    }
    recordUploadedDocuments(submissionResult.uploadedDocuments, {
      borrowerId: formState.borrowerId,
      companyName: formState.companyName,
      sector: formState.sector,
      geography: formState.geography,
    });
    recordRunResult(submissionResult.runResult, {
      companyName: formState.companyName,
      dealName: formState.dealName,
      sector: formState.sector,
      geography: formState.geography,
    });
    setPendingFiles([]);
    onCompleted?.(submissionResult.runResult);
  };

  return (
    <div className="grid gap-4" data-workspace-tick={workspaceTick}>
      {borrower ? (
        <BorrowerSummaryHeader
          borrower={borrower}
          heading="Upload & run"
          subheading={`Protected analyst session for ${sessionContext.actorLabel} | Tenant ${sessionContext.tenantId ?? "tenant_default"}`}
          actions={
            borrower.latestMemoId ? (
              <Link className="cf-button-secondary" to={`/memos/${borrower.latestMemoId}`}>
                Open memo workspace
              </Link>
            ) : undefined
          }
        />
      ) : null}

      {!sessionContext.authTokenPresent ? (
        <StatusBanner
          tone="warning"
          title="Protected routes need credentials"
          message="Document upload and persisted analyst actions require the configured API auth token. Local deal intake and memo review remain visible for demo safety."
        />
      ) : null}

      {status === "creating_deal" || status === "uploading_documents" || status === "running_underwriting" ? (
        <StatusBanner
          tone="loading"
          title="Executing underwriting workflow"
          message="CreditFlow is registering the deal, staging uploaded documents, and running the underwriting graph."
          meta={status.split("_").join(" ")}
        />
      ) : null}
      {errorMessage ? (
        <StatusBanner tone="error" title="Underwriting submission failed" message={errorMessage} />
      ) : null}
      {result?.runResult.warnings.length ? (
        <StatusBanner
          tone="warning"
          title="Workflow completed with explicit limits"
          message="Review the workflow warnings below before using this memo for analyst decisioning."
        />
      ) : null}
      {result ? (
        <StatusBanner
          tone="success"
          title="Run completed"
          message={`Workflow ${result.runResult.workflow_id} completed and produced memo ${result.runResult.memo_id}.`}
          action={
            <Link className="cf-button-primary" to={`/memos/${result.runResult.memo_id}`}>
              Open memo review
            </Link>
          }
        />
      ) : null}

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(420px,0.9fr)]">
        <form className="cf-panel overflow-hidden" onSubmit={handleSubmit}>
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Run Control</p>
              <h3 className="cf-panel-title">Borrower and deal context</h3>
            </div>
          </div>
          <div className="grid gap-4 p-4">
            <div className="grid gap-3 md:grid-cols-2">
              <label className="grid gap-1">
                <span className="cf-data-label">Borrower</span>
                <select
                  className="cf-input"
                  aria-label="Borrower ID"
                  value={formState.borrowerId}
                  disabled={isSubmitting}
                  onChange={(event) => handleBorrowerChange(event.target.value)}
                >
                  {borrowerOptions.map((item) => (
                    <option key={item.borrowerId} value={item.borrowerId}>
                      {item.companyName}
                    </option>
                  ))}
                </select>
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Deal name</span>
                <input
                  className="cf-input"
                  aria-label="Deal name"
                  value={formState.dealName}
                  disabled={isSubmitting}
                  onChange={(event) => setFormState((current) => ({ ...current, dealName: event.target.value }))}
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Company name</span>
                <input
                  className="cf-input"
                  aria-label="Company name"
                  value={formState.companyName}
                  disabled={isSubmitting}
                  onChange={(event) =>
                    setFormState((current) => {
                      const nextCompanyName = event.target.value;
                      const seededBorrower = PORTFOLIO_SEED.find((item) => item.borrowerId === current.borrowerId);
                      if (seededBorrower && nextCompanyName.trim() === seededBorrower.companyName) {
                        return {
                          ...current,
                          companyName: nextCompanyName,
                          borrowerId: seededBorrower.borrowerId,
                        };
                      }

                      return {
                        ...current,
                        companyName: nextCompanyName,
                        borrowerId: createCustomBorrowerId(nextCompanyName),
                      };
                    })
                  }
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Sector</span>
                <input
                  className="cf-input"
                  value={formState.sector}
                  disabled={isSubmitting}
                  onChange={(event) => setFormState((current) => ({ ...current, sector: event.target.value }))}
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Geography</span>
                <input
                  className="cf-input"
                  value={formState.geography}
                  disabled={isSubmitting}
                  onChange={(event) => setFormState((current) => ({ ...current, geography: event.target.value }))}
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Measurement date</span>
                <input
                  className="cf-input"
                  type="date"
                  value={formState.measurementDate}
                  disabled={isSubmitting}
                  onChange={(event) => setFormState((current) => ({ ...current, measurementDate: event.target.value }))}
                />
              </label>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-4">
              <p className="cf-data-label">Run context</p>
              <p className="mt-2 text-sm leading-6 text-slate-300">
                {validatedExistingDealId && !formState.forceRerun
                  ? `The next upload and run will append to existing deal ${validatedExistingDealId}.`
                  : "A new deal record will be created when you submit this workflow."}
              </p>
              <p className="mt-2 text-sm text-slate-500">
                Latest run: {formatDateTime(borrowerWorkspace?.borrower.latestRunAt ?? null)} | Latest memo:{" "}
                {borrowerWorkspace?.borrower.latestMemoId ?? "none"}
              </p>
              <label className="mt-3 inline-flex items-center gap-2 text-sm text-slate-300">
                <input
                  type="checkbox"
                  checked={formState.forceRerun}
                  disabled={isSubmitting}
                  onChange={(event) => setFormState((current) => ({ ...current, forceRerun: event.target.checked }))}
                />
                Force a fresh workflow instead of reusing the latest deal context
              </label>
            </div>

            {shouldShowPreSubmissionWarning ? (
              <StatusBanner
                tone="warning"
                title="Covenant analysis will be skipped"
                message="This package can still run as a preliminary review, but covenant analysis requires covenant source documents before the memo is complete."
                details={<SkippedAnalysisList analyses={preSubmissionSkippedAnalyses} />}
              />
            ) : null}
            <div className="flex flex-wrap gap-2">
              <button type="submit" className="cf-button-primary" disabled={isSubmitting}>
                {isSubmitting ? "Running underwriting..." : "Submit underwriting run"}
              </button>
              <button
                type="button"
                className="cf-button-secondary"
                onClick={() => setPendingFiles([])}
                disabled={isSubmitting}
              >
                Clear staged documents
              </button>
            </div>
          </div>
        </form>

        <div className="grid gap-4">
          <UploadDropzone
            files={pendingFiles}
            disabled={isSubmitting}
            onFilesAdded={(files) => {
              setPendingFiles((current) => [
                ...current,
                ...createPendingUploadFiles(files, documentDefaults),
              ]);
            }}
            onFieldChange={(draftId, field, value) => {
              setPendingFiles((current) =>
                current.map((file) =>
                  file.draftId === draftId
                    ? {
                        ...file,
                        [field]: value,
                      }
                    : file,
                ),
              );
            }}
            onRemoveFile={(draftId) => {
              setPendingFiles((current) => current.filter((file) => file.draftId !== draftId));
            }}
            onLoadDemoPacket={() => {
              const seedBorrower =
                PORTFOLIO_SEED.find((item) => item.borrowerId === formState.borrowerId) ?? PORTFOLIO_SEED[0];
              setPendingFiles((current) => [
                ...current,
                ...createPendingUploadFiles(createDemoDocumentFiles(seedBorrower), documentDefaults),
              ]);
            }}
          />

          <section className="cf-panel overflow-hidden">
            <div className="cf-panel-header">
              <div>
                <p className="cf-panel-kicker">Upload Defaults</p>
                <h3 className="cf-panel-title">Document metadata controls</h3>
              </div>
            </div>
            <div className="grid gap-3 p-4 md:grid-cols-3">
              <label className="grid gap-1">
                <span className="cf-data-label">Default document type</span>
                <select
                  className="cf-input"
                  value={documentDefaults.documentType}
                  disabled={isSubmitting}
                  onChange={(event) =>
                    setDocumentDefaults((current) => ({
                      ...current,
                      documentType: event.target.value as DocumentType,
                    }))
                  }
                >
                  <option value="credit_agreement">Credit agreement</option>
                  <option value="audited_financials">Audited financials</option>
                  <option value="management_presentation">Management presentation</option>
                  <option value="compliance_certificate">Compliance certificate</option>
                  <option value="market_report">Market report</option>
                  <option value="other">Other</option>
                </select>
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Default version</span>
                <input
                  className="cf-input"
                  value={documentDefaults.documentVersion}
                  disabled={isSubmitting}
                  onChange={(event) =>
                    setDocumentDefaults((current) => ({
                      ...current,
                      documentVersion: event.target.value,
                    }))
                  }
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Default filing date</span>
                <input
                  className="cf-input"
                  type="date"
                  value={documentDefaults.filingDate}
                  disabled={isSubmitting}
                  onChange={(event) =>
                    setDocumentDefaults((current) => ({
                      ...current,
                      filingDate: event.target.value,
                    }))
                  }
                />
              </label>
            </div>
          </section>
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(420px,0.9fr)]">
        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Workflow Status</p>
              <h3 className="cf-panel-title">Current run state</h3>
            </div>
          </div>
          <div className="grid gap-3 p-4 md:grid-cols-3">
            <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
              <p className="cf-data-label">Session</p>
              <p className="mt-1 text-sm font-semibold text-slate-100">{sessionContext.actorLabel}</p>
            </div>
            <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
              <p className="cf-data-label">Borrower</p>
              <p className="mt-1 text-sm font-semibold text-slate-100">{formState.companyName}</p>
            </div>
            <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
              <p className="cf-data-label">Staged files</p>
              <p className="mt-1 text-sm font-semibold text-slate-100">{pendingFiles.length}</p>
            </div>
          </div>
          {result ? <RunSummary result={result} /> : null}
        </section>

        <RecentActivityPanel
          title="Borrower run and upload history"
          items={recentActivity}
          emptyMessage="No recorded borrower activity yet."
        />
      </section>
    </div>
  );
}

function RunSummary({ result }: { result: UnderwritingSubmissionResult }): JSX.Element {
  return (
    <div className="grid gap-3 border-t border-slate-800 p-4">
      <div className="grid gap-3 md:grid-cols-4">
        <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
          <p className="cf-data-label">Workflow</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{result.runResult.workflow_id}</p>
        </div>
        <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
          <p className="cf-data-label">Memo</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{result.runResult.memo_id}</p>
        </div>
        <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
          <p className="cf-data-label">Deal</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{result.dealId}</p>
        </div>
        <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
          <p className="cf-data-label">Uploaded docs</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{result.uploadedDocuments.length}</p>
        </div>
      </div>
      <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-4">
        <p className="cf-data-label">Preliminary Credit Recommendation</p>
        <p className="mt-2 text-sm font-semibold text-slate-100">
          {formatRiskRating(result.runResult.memo.risk_rating_recommendation)}
        </p>
        <p className="mt-2 text-sm leading-6 text-slate-300">
          {formatRecommendationText(result.runResult.memo.recommendation)}
        </p>
      </div>
      {result.runResult.warnings.length > 0 ? (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4">
          <p className="cf-data-label text-amber-200">Workflow warnings</p>
          <ul className="mt-2 grid gap-2 text-sm leading-6 text-amber-100">
            {result.runResult.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
