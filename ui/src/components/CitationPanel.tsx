import {
  formatCitationIdentifier,
  formatEvidenceExcerpt,
  formatEvidenceLocation,
} from "../services/presentation";
import type { MemoCitation, MemoRetrievalDiagnostic } from "../services/types";

interface CitationPanelProps {
  title: string;
  citations: MemoCitation[]; 
  allCitations: MemoCitation[];
  retrievalDiagnostics: MemoRetrievalDiagnostic[];
  focusLabel?: string | null;
}

function CitationBlock({
  heading,
  citations,
  emptyMessage,
}: {
  heading: string;
  citations: MemoCitation[];
  emptyMessage: string;
}): JSX.Element {
  return (
    <section className="grid gap-2">
      <div className="flex items-center justify-between">
        <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
          {heading}
        </h4>
        <span className="text-xs text-slate-500">{citations.length}</span>
      </div>
      {citations.length === 0 ? (
        <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
          {emptyMessage}
        </div>
      ) : (
        <div className="grid gap-2">
          {citations.map((citation) => (
            <article key={citation.citation_id} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
              <div className="flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">
                <span>{citation.file_name ?? citation.document_id}</span>
                <span>{formatEvidenceLocation(citation.section_id, citation.page_number)}</span>
                <span>{citation.extraction_method ?? "method n/a"}</span>
                <span>
                  {typeof citation.confidence === "number"
                    ? `Confidence ${Math.round(citation.confidence * 100)}%`
                    : "Confidence n/a"}
                </span>
              </div>
              <p className="mt-2 font-mono text-[11px] text-blue-300">
                {formatCitationIdentifier(citation.citation_id)}
              </p>
              <p className="mt-2 text-sm leading-6 text-slate-300">
                {formatEvidenceExcerpt(citation.excerpt)}
              </p>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export function CitationPanel({
  title,
  citations,
  allCitations,
  retrievalDiagnostics,
  focusLabel,
}: CitationPanelProps): JSX.Element {
  const retrievalEmptyMessage =
    citations.length > 0 || allCitations.length > 0
      ? "This section is grounded directly from extracted document pages. No retrieval query was required for the focused evidence."
      : "No retrieval diagnostics are available for this section yet.";

  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Evidence Drawer</p>
          <h3 className="cf-panel-title">{title}</h3>
          {focusLabel ? (
            <p className="mt-1 text-xs uppercase tracking-[0.18em] text-blue-300">Focused Value: {focusLabel}</p>
          ) : null}
        </div>
        <span className="text-xs text-slate-500">{citations.length} focused</span>
      </div>
      <div className="cf-panel-body grid gap-4">
        <section className="grid gap-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
              Retrieval Diagnostics
            </h4>
            <span className="text-xs text-slate-500">{retrievalDiagnostics.length}</span>
          </div>
          {retrievalDiagnostics.length === 0 ? (
            <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
              {retrievalEmptyMessage}
            </div>
          ) : (
            <div className="grid gap-2">
              {retrievalDiagnostics.map((diagnostic) => (
                <article
                  key={`${diagnostic.agent_name}:${diagnostic.query}`}
                  className="rounded-md border border-slate-800 bg-slate-950/80 p-3"
                >
                  <div className="flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">
                    <span>{diagnostic.agent_name}</span>
                    <span>{diagnostic.hit_count} hit(s)</span>
                    <span>
                      Docs {diagnostic.source_document_ids.length > 0 ? diagnostic.source_document_ids.join(", ") : "n/a"}
                    </span>
                    <span>
                      Pages {diagnostic.page_coverage.length > 0 ? diagnostic.page_coverage.join(", ") : "n/a"}
                    </span>
                  </div>
                  <p className="mt-2 font-mono text-[11px] text-emerald-300">{diagnostic.query}</p>
                  {diagnostic.top_hits.length > 0 ? (
                    <div className="mt-3 grid gap-2">
                      {diagnostic.top_hits.map((hit) => (
                        <div key={hit.citation_id} className="rounded-md border border-slate-800 bg-slate-900/80 px-3 py-2">
                          <div className="flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">
                            <span>{hit.file_name ?? hit.document_id}</span>
                            <span>{formatEvidenceLocation(hit.section_id, hit.page_number)}</span>
                            <span>{hit.extraction_method ?? "method n/a"}</span>
                            <span>{hit.ocr_used ? "OCR used" : "OCR not used"}</span>
                          </div>
                          <p className="mt-2 text-sm leading-6 text-slate-300">
                            {formatEvidenceExcerpt(hit.excerpt)}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </article>
              ))}
            </div>
          )}
        </section>
        <CitationBlock
          heading="Section Evidence"
          citations={citations}
          emptyMessage="Select a memo section to inspect document-backed evidence."
        />
        <CitationBlock
          heading="Memo-Level Evidence"
          citations={allCitations}
          emptyMessage="No memo-level evidence was returned."
        />
      </div>
    </section>
  );
}
