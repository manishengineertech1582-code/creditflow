import { useEffect, useState } from "react";

import {
  cx,
  formatAnalystDecisionWithActor,
} from "../services/presentation";
import type {
  AnalystActionRequest,
  AnalystActionResponse,
  AnalystDecision,
  AnalystSubjectType,
} from "../services/types";

export interface AnalystDecisionSubjectOption {
  label: string;
  subjectType: AnalystSubjectType;
  subjectId?: string | null;
}

interface AnalystActionBarProps {
  subjectOptions: AnalystDecisionSubjectOption[];
  actions: AnalystActionResponse[];
  isSubmitting: boolean;
  errorMessage: string | null;
  onSubmit: (payload: AnalystActionRequest) => Promise<void>;
}

function toSubjectKey(option: AnalystDecisionSubjectOption): string {
  return `${option.subjectType}:${option.subjectId ?? "root"}`;
}

function decisionClass(decision: AnalystDecision): string {
  if (decision === "ACCEPT") {
    return "border-emerald-500 bg-emerald-500/20 text-emerald-100";
  }
  if (decision === "EDIT") {
    return "border-amber-500 bg-amber-500/20 text-amber-100";
  }
  return "border-red-500 bg-red-500/20 text-red-100";
}

export function AnalystActionBar({
  subjectOptions,
  actions,
  isSubmitting,
  errorMessage,
  onSubmit,
}: AnalystActionBarProps): JSX.Element {
  const [selectedSubjectKey, setSelectedSubjectKey] = useState<string>(
    toSubjectKey(subjectOptions[0] ?? { label: "Memo", subjectType: "MEMO" }),
  );
  const [editNotes, setEditNotes] = useState<string>("");

  useEffect(() => {
    if (subjectOptions.length === 0) {
      return;
    }
    setSelectedSubjectKey((current) => {
      const stillValid = subjectOptions.some((option) => toSubjectKey(option) === current);
      return stillValid ? current : toSubjectKey(subjectOptions[0]);
    });
  }, [subjectOptions]);

  const selectedSubject =
    subjectOptions.find((option) => toSubjectKey(option) === selectedSubjectKey) ?? subjectOptions[0];
  const latestAction =
    actions.find(
      (action) =>
        action.subject_type === selectedSubject?.subjectType &&
        (action.subject_id ?? null) === (selectedSubject?.subjectId ?? null),
    ) ?? null;

  const submitDecision = async (decision: AnalystDecision): Promise<void> => {
    if (!selectedSubject) {
      return;
    }

    await onSubmit({
      decision,
      subject_type: selectedSubject.subjectType,
      subject_id: selectedSubject.subjectId ?? null,
      rationale: editNotes || null,
      edited_payload: decision === "EDIT" && editNotes ? { analyst_note: editNotes } : {},
    });

    if (decision !== "EDIT") {
      setEditNotes("");
    }
  };

  return (
    <section
      aria-label="Sticky analyst action bar"
      className="sticky bottom-4 z-20 rounded-xl border border-slate-700 bg-bg/95 p-4 shadow-panel backdrop-blur"
    >
      <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div className="grid flex-1 gap-3 xl:grid-cols-[280px_minmax(0,1fr)]">
          <label className="grid gap-1">
            <span className="cf-data-label">Review Scope</span>
            <select
              className="cf-input"
              value={selectedSubjectKey}
              onChange={(event) => setSelectedSubjectKey(event.target.value)}
            >
              {subjectOptions.map((option) => (
                <option key={toSubjectKey(option)} value={toSubjectKey(option)}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1">
            <span className="cf-data-label">Analyst Notes / Requested Revisions</span>
            <textarea
              className="cf-input min-h-[84px]"
              rows={3}
              value={editNotes}
              onChange={(event) => setEditNotes(event.target.value)}
              placeholder="Capture approval rationale, requested revisions, or escalation notes for the selected review scope."
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button type="button" className="cf-button-primary" onClick={() => void submitDecision("ACCEPT")} disabled={isSubmitting}>
            Accept
          </button>
          <button type="button" className="cf-button-secondary" onClick={() => void submitDecision("EDIT")} disabled={isSubmitting}>
            Request edits
          </button>
          <button type="button" className="cf-button-ghost border border-slate-700" onClick={() => void submitDecision("REJECT")} disabled={isSubmitting}>
            Reject
          </button>
        </div>
      </div>

      <div className="mt-4 flex flex-col gap-2 border-t border-slate-800 pt-3 text-sm text-slate-400 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-2">
          <span className="cf-data-label">Recorded Review State</span>
          {latestAction ? (
            <span className={cx("rounded-md border px-2 py-1 text-xs font-semibold uppercase tracking-[0.12em]", decisionClass(latestAction.decision))}>
              {formatAnalystDecisionWithActor(latestAction.decision, latestAction.actor_name)}
            </span>
          ) : (
            <span>No recorded analyst decision for this scope.</span>
          )}
        </div>
        {errorMessage ? <span className="text-sm text-red-300">{errorMessage}</span> : null}
      </div>
    </section>
  );
}
