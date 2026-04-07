import { cx } from "../services/presentation";
import type { CriticAssessmentPayload } from "../services/types";

interface CriticPanelProps {
  criticAssessment?: CriticAssessmentPayload | null;
}

function severityClass(value: string): string {
  if (value === "CRITICAL" || value === "HIGH") {
    return "border-red-500/30 bg-red-500/10 text-red-200";
  }
  if (value === "MODERATE") {
    return "border-amber-500/30 bg-amber-500/10 text-amber-200";
  }
  return "border-emerald-500/30 bg-emerald-500/10 text-emerald-200";
}

export function CriticPanel({ criticAssessment }: CriticPanelProps): JSX.Element {
  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Quality Review</p>
          <h3 className="cf-panel-title">Review findings</h3>
        </div>
        <div className="text-right">
          <p className="cf-data-label">Confidence Delta</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">
            {criticAssessment ? criticAssessment.overall_confidence_adjustment.toFixed(2) : "0.00"}
          </p>
        </div>
      </div>
      <div className="cf-panel-body grid gap-4">
        <div className="grid grid-cols-2 gap-2 xl:grid-cols-4">
          <article className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
            <p className="cf-data-label">Issues</p>
            <p className="mt-1 text-lg font-semibold text-slate-100">
              {criticAssessment?.issues_detected.length ?? 0}
            </p>
          </article>
          <article className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
            <p className="cf-data-label">Inconsistencies</p>
            <p className="mt-1 text-lg font-semibold text-slate-100">
              {criticAssessment?.inconsistencies.length ?? 0}
            </p>
          </article>
          <article className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
            <p className="cf-data-label">Unsupported Claims</p>
            <p className="mt-1 text-lg font-semibold text-slate-100">
              {criticAssessment?.hallucination_flags.length ?? 0}
            </p>
          </article>
          <article className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
            <p className="cf-data-label">Policy</p>
            <p className="mt-1 text-lg font-semibold text-slate-100">
              {criticAssessment?.policy_violations.length ?? 0}
            </p>
          </article>
        </div>

        {!criticAssessment ? (
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            No quality review findings were returned for this workflow.
          </div>
        ) : (
          <div className="grid gap-4">
            <section>
              <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                Open findings
              </h4>
              <div className="mt-2 grid gap-2">
                {criticAssessment.issues_detected.length === 0 ? (
                  <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                    No open quality review findings.
                  </div>
                ) : (
                  criticAssessment.issues_detected.map((issue) => (
                    <article key={issue.issue_id} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="text-sm font-semibold text-slate-100">{issue.category}</p>
                          <p className="mt-1 text-sm text-slate-300">{issue.description}</p>
                        </div>
                        <span className={cx("cf-badge", severityClass(issue.severity))}>{issue.severity}</span>
                      </div>
                      {issue.affected_fields.length > 0 ? (
                        <p className="mt-2 text-xs text-slate-500">
                          Affected fields: {issue.affected_fields.join(", ")}
                        </p>
                      ) : null}
                    </article>
                  ))
                )}
              </div>
            </section>

            <section className="grid gap-3">
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                  Consistency checks
                </h4>
                <ul className="mt-2 grid gap-2">
                  {(criticAssessment.inconsistencies.length > 0
                    ? criticAssessment.inconsistencies
                    : ["No inconsistencies reported."]).map((item) => (
                    <li key={item} className="rounded-md border border-slate-800 bg-slate-950/80 px-3 py-2 text-sm text-slate-300">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                  Policy checks
                </h4>
                <ul className="mt-2 grid gap-2">
                  {(criticAssessment.policy_violations.length > 0
                    ? criticAssessment.policy_violations
                    : ["No policy violations reported."]).map((item) => (
                    <li key={item} className="rounded-md border border-slate-800 bg-slate-950/80 px-3 py-2 text-sm text-slate-300">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          </div>
        )}
      </div>
    </section>
  );
}
