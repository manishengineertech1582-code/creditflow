import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  AnalystActionBar,
  type AnalystDecisionSubjectOption,
} from "../../components/AnalystActionBar";
import { BorrowerSummaryHeader } from "../../components/BorrowerSummaryHeader";
import { CitationPanel } from "../../components/CitationPanel";
import { CriticPanel } from "../../components/CriticPanel";
import { MemoSectionCard } from "../../components/MemoSectionCard";
import { RecentActivityPanel } from "../../components/RecentActivityPanel";
import { SkippedAnalysisList } from "../../components/SkippedAnalysisList";
import { StatusBanner } from "../../components/StatusBanner";
import { useMemoRecord } from "../../hooks/useMemo";
import { ApiClientError, CreditFlowApiClient } from "../../services/api";
import { deriveMemoSkippedAnalyses } from "../../services/analysisRequirements";
import {
  formatCurrencyMillions,
  formatAnalystDecision,
  formatRecommendationText,
  formatRiskRating,
  formatSubjectLabel,
  formatWorkflowMemoState,
} from "../../services/presentation";
import {
  getBorrowerWorkspaceView,
  getRecentActivity,
  recordAnalystAction,
  selectBorrower,
} from "../../services/workspace";
import type {
  AnalystActionRequest,
  AnalystActionResponse,
  CreditMemoPayload,
  MemoSection,
} from "../../services/types";

interface MemoReviewPageProps {
  client: CreditFlowApiClient;
  memoId?: string;
}

function toSectionList(payload: CreditMemoPayload): MemoSection[] {
  return [
    payload.deal_summary,
    payload.borrower_overview,
    payload.financial_analysis_section,
    payload.covenant_section,
    payload.industry_risk_section,
    payload.key_risks_section,
    payload.mitigants_section,
  ];
}

function buildSubjectOptions(payload: CreditMemoPayload): AnalystDecisionSubjectOption[] {
  return [
    {
      label: "Full memo review",
      subjectType: "MEMO",
      subjectId: null,
    },
    ...toSectionList(payload).map((section) => ({
      label: section.title,
      subjectType: "MEMO_SECTION" as const,
      subjectId: section.section_id,
    })),
  ];
}

function latestActionForSection(
  actions: AnalystActionResponse[],
  sectionId: string,
): AnalystActionResponse | null {
  return actions.find(
    (action) => action.subject_type === "MEMO_SECTION" && action.subject_id === sectionId,
  ) ?? null;
}

function valueForLabel(section: MemoSection, label: string): string | null {
  return section.attributed_values.find((item) => item.label.toLowerCase() === label.toLowerCase())?.value ?? null;
}

export function MemoReviewPage({ client, memoId }: MemoReviewPageProps): JSX.Element {
  const params = useParams();
  const resolvedMemoId = memoId ?? params.memoId;
  const { isLoading, memo, errorMessage, isMissingMemo, refresh } = useMemoRecord(
    client,
    resolvedMemoId,
  );
  const [activeSectionId, setActiveSectionId] = useState<string>("deal_summary");
  const [focusedValueId, setFocusedValueId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [isSubmittingAction, setIsSubmittingAction] = useState<boolean>(false);

  useEffect(() => {
    if (memo?.borrower_id) {
      selectBorrower(memo.borrower_id);
    }
  }, [memo?.borrower_id]);

  useEffect(() => {
    setActiveSectionId("deal_summary");
    setFocusedValueId(null);
  }, [resolvedMemoId]);

  const handleSelectSection = (sectionId: string): void => {
    setActiveSectionId(sectionId);
    setFocusedValueId(null);
  };

  const handleFocusValue = (sectionId: string, valueId: string): void => {
    setActiveSectionId(sectionId);
    setFocusedValueId(valueId);
  };

  if (!resolvedMemoId) {
    return (
      <StatusBanner
        tone="info"
        title="No memo selected"
        message="Run underwriting first or open a stored memo by memo identifier."
      />
    );
  }

  if (isLoading) {
    return (
      <StatusBanner tone="loading" title="Loading memo" message={`Fetching memo ${resolvedMemoId}.`} />
    );
  }

  if (errorMessage) {
    return (
      <StatusBanner
        tone="error"
        title="Unable to load memo"
        message={errorMessage}
        action={
          <div className="flex flex-wrap gap-2">
            <button className="cf-button-primary" type="button" onClick={() => void refresh()}>
              Retry
            </button>
            {isMissingMemo ? (
              <>
                <Link className="cf-button-secondary" to="/runs">
                  Open runs
                </Link>
                <Link className="cf-button-secondary" to="/underwriting">
                  Launch underwriting
                </Link>
              </>
            ) : null}
          </div>
        }
      />
    );
  }

  if (!memo) {
    return (
      <StatusBanner
        tone="warning"
        title="Memo unavailable"
        message="No memo payload was returned by the backend."
      />
    );
  }

  const payload = memo.payload;
  const skippedAnalyses = deriveMemoSkippedAnalyses(payload);
  const sections = toSectionList(payload);
  const sectionTitleById = new Map(sections.map((section) => [section.section_id, section.title]));
  const activeSection = sections.find((section) => section.section_id === activeSectionId) ?? sections[0];
  const focusedValue =
    activeSection?.attributed_values.find((attributedValue) => attributedValue.value_id === focusedValueId) ?? null;
  const borrowerView = getBorrowerWorkspaceView(memo.borrower_id);
  const recentActivity = getRecentActivity(6).filter((item) => item.borrowerId === memo.borrower_id);
  const financialSection = payload.financial_analysis_section;
  const summaryMetrics = [
    {
      label: "Total Debt",
      value:
        valueForLabel(financialSection, "Total Debt") ??
        (borrowerView ? formatCurrencyMillions(borrowerView.borrower.exposureUsdMm) : "N/A"),
    },
    {
      label: "Leverage",
      value:
        valueForLabel(financialSection, "Leverage Ratio") ??
        (borrowerView ? `${borrowerView.borrower.leverageRatio.toFixed(1)}x` : "N/A"),
    },
    {
      label: "DSCR",
      value: valueForLabel(financialSection, "DSCR") ?? (borrowerView ? `${borrowerView.borrower.dscr.toFixed(1)}x` : "N/A"),
    },
    {
      label: "Liquidity",
      value:
        valueForLabel(financialSection, "Liquidity") ??
        (borrowerView ? formatCurrencyMillions(borrowerView.borrower.liquidityUsdMm) : "N/A"),
    },
  ];

  const handleSubmitAction = async (request: AnalystActionRequest): Promise<void> => {
    setIsSubmittingAction(true);
    setActionError(null);
    try {
      const action = await client.createAnalystAction(memo.memo_id, request);
      recordAnalystAction(action, {
        borrowerId: memo.borrower_id,
        companyName: borrowerView?.borrower.companyName ?? memo.borrower_id,
        route: `/memos/${memo.memo_id}`,
      });
      await refresh();
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.payload?.message ?? error.message
          : "Unable to persist analyst action.";
      setActionError(message);
    } finally {
      setIsSubmittingAction(false);
    }
  };

  return (
    <div className="grid gap-4">
      {memo.placeholder_output ? (
        <StatusBanner
          tone="warning"
          eyebrow="Evidence status"
          title="Fallback data detected"
          message="This memo is marked as degraded or placeholder output. Do not use it for underwriting decisions until grounded evidence is available."
        />
      ) : null}

      {borrowerView ? (
        <BorrowerSummaryHeader
          borrower={borrowerView.borrower}
          heading="Memo review workspace"
          subheading={`Workflow ${memo.workflow_id} | Memo ${memo.memo_id}`}
          summaryMetrics={summaryMetrics}
          actions={
            <>
              <Link className="cf-button-secondary" to={`/borrowers/${memo.borrower_id}`}>
                Borrower detail
              </Link>
              <Link className="cf-button-primary" to={`/underwriting?borrowerId=${memo.borrower_id}`}>
                Upload & rerun
              </Link>
            </>
          }
        />
      ) : null}

      <StatusBanner
        tone={skippedAnalyses.length > 0 ? "warning" : "info"}
        eyebrow="Memo status"
        title="Preliminary credit recommendation"
        message={formatRecommendationText(payload.recommendation)}
        details={
          skippedAnalyses.length > 0 ? <SkippedAnalysisList analyses={skippedAnalyses} /> : undefined
        }
        meta={formatWorkflowMemoState(memo.workflow_id, memo.placeholder_output)}
      />

      <section className="grid gap-4 xl:grid-cols-memo">
        <div className="grid gap-4">
          <section className="cf-panel overflow-hidden">
            <div className="cf-panel-header">
              <div>
                <p className="cf-panel-kicker">Memo Structure</p>
                <h3 className="cf-panel-title">Section review</h3>
              </div>
              <span className="text-xs text-slate-500">
                {sections.length} sections | {formatRiskRating(payload.risk_rating_recommendation)}
              </span>
            </div>
            <div className="grid gap-3 p-4">
              {sections.map((section) => (
                <MemoSectionCard
                  key={section.section_id}
                  section={section}
                  isActive={section.section_id === activeSection.section_id}
                  lastAction={latestActionForSection(memo.analyst_actions, section.section_id)}
                  onSelect={handleSelectSection}
                  focusedValueId={section.section_id === activeSection.section_id ? focusedValueId : null}
                  onFocusValue={handleFocusValue}
                />
              ))}
            </div>
          </section>
        </div>

        <aside className="grid gap-4">
          <CitationPanel
            title={activeSection ? `${activeSection.title} evidence` : "Supporting evidence"}
            citations={focusedValue?.citations ?? activeSection?.citations ?? []}
            allCitations={payload.citations}
            retrievalDiagnostics={activeSection?.retrieval_diagnostics ?? []}
            focusLabel={focusedValue?.label ?? null}
          />
          <CriticPanel criticAssessment={memo.critic_assessment} />
          <RecentActivityPanel
            title="Memo activity"
            items={recentActivity}
            emptyMessage="No recent borrower activity recorded for this memo yet."
          />
        </aside>
      </section>

      <section className="cf-panel overflow-hidden">
        <div className="cf-panel-header">
          <div>
            <p className="cf-panel-kicker">Analyst Review Log</p>
            <h3 className="cf-panel-title">Recorded decisions</h3>
          </div>
        </div>
        <div className="p-4">
          {memo.analyst_actions.length === 0 ? (
            <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
              No recorded analyst decisions yet for this memo.
            </div>
          ) : (
            <ul className="grid gap-3">
              {memo.analyst_actions.map((action) => (
                <li key={action.action_id} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-slate-100">
                        {formatAnalystDecision(action.decision)}
                      </p>
                      <p className="mt-1 text-sm text-slate-400">
                        {action.subject_type === "MEMO"
                          ? "Full memo review"
                          : sectionTitleById.get(action.subject_id ?? "") ??
                            formatSubjectLabel(action.subject_id ?? action.subject_type)}
                      </p>
                    </div>
                    <div className="text-right text-xs text-slate-500">
                      <p>{action.actor_name}</p>
                      <p className="mt-1">{new Date(action.created_at).toLocaleString()}</p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <AnalystActionBar
        subjectOptions={buildSubjectOptions(payload)}
        actions={memo.analyst_actions}
        isSubmitting={isSubmittingAction}
        errorMessage={actionError}
        onSubmit={handleSubmitAction}
      />
    </div>
  );
}
