import { cx, formatAnalystDecision, formatTraceSummary } from "../services/presentation";
import type { AnalystActionResponse, MemoSection } from "../services/types";

interface MemoSectionCardProps {
  section: MemoSection;
  isActive: boolean;
  lastAction?: AnalystActionResponse | null;
  onSelect: (sectionId: string) => void;
  focusedValueId?: string | null;
  onFocusValue?: (sectionId: string, valueId: string) => void;
}

export function MemoSectionCard({
  section,
  isActive,
  lastAction,
  onSelect,
  focusedValueId,
  onFocusValue,
}: MemoSectionCardProps): JSX.Element {
  return (
    <article
      className={cx(
        "rounded-xl border bg-panel p-4 shadow-panel transition",
        isActive ? "border-blue-500/50 bg-slate-900" : "border-slate-800",
      )}
    >
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="cf-panel-kicker">{section.section_id}</p>
          <h3 className="mt-2 text-base font-semibold text-slate-100">{section.title}</h3>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-right">
          <p className="text-xs text-slate-400">
            Confidence {Math.round(section.confidence_score * 100)}%
          </p>
          {lastAction ? (
            <span className="cf-badge border-amber-500/30 bg-amber-500/10 text-amber-300">
              {formatAnalystDecision(lastAction.decision)}
            </span>
          ) : null}
        </div>
      </header>
      <p className="mt-3 text-sm leading-6 text-slate-300">{section.summary}</p>
      {section.attributed_values.length > 0 ? (
        <section className="mt-4 grid gap-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
              Drillable Values
            </h4>
            <span className="text-xs text-slate-500">{section.attributed_values.length}</span>
          </div>
          <div className="grid gap-2 md:grid-cols-2">
            {section.attributed_values.map((attributedValue) => {
              const isFocused = isActive && focusedValueId === attributedValue.value_id;
              return (
                <button
                  key={attributedValue.value_id}
                  type="button"
                  className={cx(
                    "rounded-md border px-3 py-3 text-left transition",
                    isFocused
                      ? "border-blue-500/60 bg-blue-500/10"
                      : "border-slate-800 bg-slate-950/70 hover:border-slate-700",
                  )}
                  onClick={() => {
                    onSelect(section.section_id);
                    onFocusValue?.(section.section_id, attributedValue.value_id);
                  }}
                >
                  <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                    {attributedValue.label}
                  </span>
                  <span className="mt-2 block text-lg font-semibold text-slate-100">
                    {attributedValue.value}
                  </span>
                  {attributedValue.supporting_text ? (
                    <span className="mt-2 block text-sm leading-6 text-slate-400">
                      {attributedValue.supporting_text}
                    </span>
                  ) : null}
                  <span className="mt-3 block text-xs text-blue-300">
                    {attributedValue.citations.length} citation(s)
                  </span>
                </button>
              );
            })}
          </div>
        </section>
      ) : null}
      {section.bullet_points.length > 0 ? (
        <ul className="mt-4 grid gap-2">
          {section.bullet_points.map((bullet) => (
            <li key={bullet} className="rounded-md border border-slate-800 bg-slate-950/60 px-3 py-2 text-sm text-slate-300">
              {bullet}
            </li>
          ))}
        </ul>
      ) : null}
      <footer className="mt-4 flex items-center justify-between gap-3 border-t border-slate-800 pt-3 text-xs text-slate-500">
        <span>
          {section.citations.length} citation(s) | {formatTraceSummary(section.retrieval_diagnostics.length)}
        </span>
        <button type="button" className="cf-button-secondary" onClick={() => onSelect(section.section_id)}>
          View evidence
        </button>
      </footer>
    </article>
  );
}
