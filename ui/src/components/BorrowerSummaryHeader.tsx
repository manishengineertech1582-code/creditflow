import type { ReactNode } from "react";

import { formatCurrencyMillions } from "../services/presentation";
import type { PortfolioBorrowerView } from "../services/workspace";

interface BorrowerSummaryMetric {
  label: string;
  value: string;
}

interface BorrowerSummaryHeaderProps {
  borrower: PortfolioBorrowerView;
  heading?: string;
  subheading?: string;
  actions?: ReactNode;
  summaryMetrics?: BorrowerSummaryMetric[];
}

export function BorrowerSummaryHeader({
  borrower,
  heading,
  subheading,
  actions,
  summaryMetrics,
}: BorrowerSummaryHeaderProps): JSX.Element {
  const metrics = summaryMetrics ?? [
    {
      label: "Exposure",
      value: formatCurrencyMillions(borrower.exposureUsdMm),
    },
    {
      label: "Leverage",
      value: `${borrower.leverageRatio.toFixed(1)}x`,
    },
    {
      label: "DSCR",
      value: `${borrower.dscr.toFixed(1)}x`,
    },
    {
      label: "Liquidity",
      value: formatCurrencyMillions(borrower.liquidityUsdMm),
    },
  ];

  return (
    <section className="cf-panel overflow-hidden">
      <div className="grid gap-4 border-b border-slate-800 px-4 py-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(320px,0.75fr)]">
        <div>
          <p className="cf-panel-kicker">{heading ?? "Borrower Workspace"}</p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-100">{borrower.companyName}</h2>
          <p className="mt-2 text-sm text-slate-400">
            {subheading ?? `${borrower.facilityLabel} | ${borrower.sponsorName}`}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <span className="cf-badge border-blue-500/30 bg-blue-500/10 text-blue-300">{borrower.latestRiskRating}</span>
            <span className="cf-badge border-slate-700 bg-slate-900 text-slate-300">{borrower.watchStatus}</span>
            <span className="cf-badge border-slate-700 bg-slate-900 text-slate-300">{borrower.sector}</span>
            <span className="cf-badge border-slate-700 bg-slate-900 text-slate-300">{borrower.geography}</span>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
          {metrics.map((metric) => (
            <div key={metric.label}>
              <p className="cf-data-label">{metric.label}</p>
              <p className="mt-1 text-lg font-semibold text-slate-100">{metric.value}</p>
            </div>
          ))}
        </div>
      </div>
      {actions ? <div className="flex flex-wrap gap-2 px-4 py-3">{actions}</div> : null}
    </section>
  );
}
