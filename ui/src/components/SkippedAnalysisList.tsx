import { formatDocumentTypeList, formatSkippedAnalysisImpact } from "../services/presentation";
import type { MemoSkippedAnalysis } from "../services/types";

interface SkippedAnalysisListProps {
  analyses: MemoSkippedAnalysis[];
}

export function SkippedAnalysisList({ analyses }: SkippedAnalysisListProps): JSX.Element {
  return (
    <ul className="mt-3 grid gap-2">
      {analyses.map((analysis) => (
        <li
          key={analysis.analysis_id}
          className="rounded-md border border-slate-700/80 bg-slate-950/60 px-3 py-3"
        >
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
            {analysis.analysis_label}
          </p>
          <p className="mt-1 text-sm leading-6 text-slate-200">{analysis.reason}</p>
          <p className="mt-1 text-xs text-slate-400">
            Required documents: {formatDocumentTypeList(analysis.required_document_types)}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            Review impact: {formatSkippedAnalysisImpact(analysis.blocking)}
          </p>
          <p className="mt-1 text-xs font-medium text-amber-100">{analysis.call_to_action}</p>
        </li>
      ))}
    </ul>
  );
}
