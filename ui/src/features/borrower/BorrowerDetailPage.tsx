import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { BorrowerSummaryHeader } from "../../components/BorrowerSummaryHeader";
import { RecentActivityPanel } from "../../components/RecentActivityPanel";
import { StatusBanner } from "../../components/StatusBanner";
import { useMemoRecord } from "../../hooks/useMemo";
import type { CreditFlowApiClient } from "../../services/api";
import {
  formatAnalystDecision,
  formatDateTime,
  formatRecommendationText,
  formatRiskRating,
  formatSubjectLabel,
} from "../../services/presentation";
import {
  getBorrowerWorkspaceView,
  getRecentActivity,
  selectBorrower,
  subscribeToWorkspaceUpdates,
} from "../../services/workspace";

interface BorrowerDetailPageProps {
  client: CreditFlowApiClient;
}

export function BorrowerDetailPage({ client }: BorrowerDetailPageProps): JSX.Element {
  const params = useParams();
  const borrowerId = params.borrowerId ?? "";
  const [workspaceTick, setWorkspaceTick] = useState<number>(0);
  const borrowerView = getBorrowerWorkspaceView(borrowerId);
  const memoRecord = useMemoRecord(client, borrowerView?.latestMemo?.memoId ?? undefined);

  useEffect(() => {
    if (!borrowerId) {
      return;
    }

    selectBorrower(borrowerId);
    const unsubscribe = subscribeToWorkspaceUpdates(() => {
      setWorkspaceTick((current) => current + 1);
    });
    return unsubscribe;
  }, [borrowerId]);

  if (!borrowerView) {
    return (
      <StatusBanner
        tone="warning"
        title="Borrower unavailable"
        message="This borrower is not present in the seeded portfolio or current workspace."
      />
    );
  }

  const latestMemo = memoRecord.memo ? memoRecord.memo : borrowerView.latestMemo;
  const recentActivity = getRecentActivity(8).filter((item) => item.borrowerId === borrowerId);

  return (
    <div className="grid gap-4" data-workspace-tick={workspaceTick}>
      <BorrowerSummaryHeader
        borrower={borrowerView.borrower}
        heading="Borrower detail"
        subheading={`Latest review ${formatDateTime(borrowerView.borrower.latestRunAt)} | ${borrowerView.borrower.sponsorName}`}
        actions={
          <>
            <Link className="cf-button-primary" to={`/underwriting?borrowerId=${borrowerId}`}>
              Upload & run
            </Link>
            {borrowerView.borrower.latestMemoId ? (
              <Link className="cf-button-secondary" to={`/memos/${borrowerView.borrower.latestMemoId}`}>
                Open memo
              </Link>
            ) : null}
          </>
        }
      />

      {memoRecord.errorMessage ? (
        <StatusBanner
          tone="warning"
          title="Latest memo refresh failed"
          message={memoRecord.errorMessage}
        />
      ) : null}

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(360px,0.8fr)]">
        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Risk Snapshot</p>
              <h3 className="cf-panel-title">Latest underwriting posture</h3>
            </div>
          </div>
          <div className="grid gap-4 p-4">
            <dl className="grid gap-3 md:grid-cols-2">
              <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
                <dt className="cf-data-label">Risk rating</dt>
                <dd className="mt-1 text-sm font-semibold text-slate-100">
                  {formatRiskRating(borrowerView.borrower.latestRiskRating)}
                </dd>
              </div>
              <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
                <dt className="cf-data-label">Watch status</dt>
                <dd className="mt-1 text-sm font-semibold text-slate-100">
                  {borrowerView.borrower.watchStatus}
                </dd>
              </div>
              <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
                <dt className="cf-data-label">Critic findings</dt>
                <dd className="mt-1 text-sm font-semibold text-slate-100">
                  {borrowerView.borrower.latestCriticIssueCount}
                </dd>
              </div>
              <div className="rounded-md border border-slate-800 bg-slate-950/70 p-3">
                <dt className="cf-data-label">Latest workflow</dt>
                <dd className="mt-1 text-sm font-semibold text-slate-100">
                  {borrowerView.borrower.latestWorkflowId ?? "No workflow recorded"}
                </dd>
              </div>
            </dl>
            {latestMemo ? (
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-4">
                <p className="cf-data-label">Latest recommendation</p>
                <p className="mt-2 text-sm leading-6 text-slate-300">
                  {formatRecommendationText(
                    memoRecord.memo?.payload.recommendation ?? borrowerView.latestMemo?.recommendation,
                  )}
                </p>
              </div>
            ) : (
              <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                No memo snapshot is available yet for this borrower.
              </div>
            )}
          </div>
        </section>

        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Document Ledger</p>
              <h3 className="cf-panel-title">Latest documents</h3>
            </div>
          </div>
          <div className="p-4">
            {borrowerView.recentDocuments.length === 0 ? (
              <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                No uploaded documents have been recorded yet.
              </div>
            ) : (
              <ul className="grid gap-3">
                {borrowerView.recentDocuments.map((document) => (
                  <li key={document.documentId} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold text-slate-100">{document.fileName}</p>
                        <p className="mt-1 text-xs text-slate-500">
                          {document.documentType} | {document.documentVersion}
                        </p>
                      </div>
                      <span className="text-xs text-slate-500">{formatDateTime(document.uploadedAt)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </section>

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(360px,0.8fr)]">
        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Runs</p>
              <h3 className="cf-panel-title">Latest underwriting runs</h3>
            </div>
          </div>
          <div className="p-4">
            {borrowerView.recentRuns.length === 0 ? (
              <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                No underwriting runs have been recorded for this borrower yet.
              </div>
            ) : (
              <ul className="grid gap-3">
                {borrowerView.recentRuns.map((run) => (
                  <li key={run.workflowId} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold text-slate-100">{run.dealName}</p>
                        <p className="mt-1 text-sm text-slate-400">
                          {formatRiskRating(run.riskRatingRecommendation)}
                        </p>
                      </div>
                      <div className="text-right text-xs text-slate-500">
                        <p>{run.status}</p>
                        <p className="mt-1">{formatDateTime(run.completedAt)}</p>
                        <Link className="mt-2 inline-block text-blue-400 hover:text-blue-300" to={`/memos/${run.memoId}`}>
                          Review memo
                        </Link>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Analyst Actions</p>
              <h3 className="cf-panel-title">Recorded decisions</h3>
            </div>
          </div>
          <div className="p-4">
            {borrowerView.recentActions.length === 0 && !(memoRecord.memo?.analyst_actions.length) ? (
              <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                No recorded analyst decisions yet.
              </div>
            ) : (
              <ul className="grid gap-3">
                {(memoRecord.memo?.analyst_actions ?? borrowerView.recentActions).map((action) => (
                  <li key={action.action_id} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold text-slate-100">
                          {formatAnalystDecision(action.decision)}
                        </p>
                        <p className="mt-1 text-sm text-slate-400">
                          {action.subject_type === "MEMO"
                            ? "Full memo review"
                            : formatSubjectLabel(action.subject_id ?? action.subject_type)}
                        </p>
                      </div>
                      <div className="text-right text-xs text-slate-500">
                        <p>{action.actor_name}</p>
                        <p className="mt-1">{formatDateTime(action.created_at)}</p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </section>

      <RecentActivityPanel
        title="Borrower activity"
        items={recentActivity}
        emptyMessage="No borrower-specific activity has been recorded yet."
      />
    </div>
  );
}
