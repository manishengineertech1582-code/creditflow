import { Link } from "react-router-dom";

import { KpiCard } from "../../components/KpiCard";
import { WatchlistTable } from "../../components/WatchlistTable";
import { formatCompactCurrencyMillions } from "../../services/presentation";
import { getDashboardMetrics, getPortfolioBorrowers, getWorkspaceAlerts } from "../../services/workspace";

export function PortfolioPage(): JSX.Element {
  const borrowers = getPortfolioBorrowers();
  const metrics = getDashboardMetrics();
  const alerts = getWorkspaceAlerts(6);

  return (
    <div className="grid gap-4">
      <section className="cf-panel overflow-hidden">
        <div className="grid gap-4 px-4 py-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(320px,0.7fr)]">
          <div>
            <p className="cf-panel-kicker">Portfolio</p>
            <h2 className="mt-2 text-2xl font-semibold text-slate-100">Portfolio risk overview</h2>
            <p className="mt-2 text-sm leading-6 text-slate-400">
              Full borrower coverage with watchlist posture, sponsor context, and latest memo-linked workflow state.
            </p>
          </div>
          <div className="grid gap-2 rounded-lg border border-slate-800 bg-slate-950/70 p-4">
            <p className="cf-data-label">Active escalations</p>
            <p className="text-sm text-slate-300">{alerts.length} open alert(s) across the current portfolio.</p>
            <Link className="text-sm text-blue-400 hover:text-blue-300" to="/alerts">
              Open alert workspace
            </Link>
          </div>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Borrowers" value={borrowers.length.toString()} detail="Current monitored names" />
        <KpiCard
          label="Exposure"
          value={formatCompactCurrencyMillions(metrics.totalExposureUsdMm)}
          detail="Aggregate monitored exposure"
        />
        <KpiCard
          label="Watchlist"
          value={metrics.watchlistCount.toString()}
          detail="Names in Watch or Monitor state"
          tone="warning"
        />
        <KpiCard
          label="Critic Escalations"
          value={metrics.criticEscalations.toString()}
          detail="Latest memo critic findings requiring review"
          tone="positive"
        />
      </section>

      <section className="cf-panel overflow-hidden">
        <div className="cf-panel-header">
          <div>
            <p className="cf-panel-kicker">Portfolio Table</p>
            <h3 className="cf-panel-title">Enterprise borrower coverage</h3>
          </div>
        </div>
        <div className="cf-panel-body">
          <WatchlistTable borrowers={borrowers} />
        </div>
      </section>
    </div>
  );
}
