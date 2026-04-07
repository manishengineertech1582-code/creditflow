import { Link } from "react-router-dom";

import { KpiCard } from "../../components/KpiCard";
import { RecentActivityPanel } from "../../components/RecentActivityPanel";
import { StatusBanner } from "../../components/StatusBanner";
import { WatchlistTable } from "../../components/WatchlistTable";
import type { CreditFlowApiClient } from "../../services/api";
import { formatCompactCurrencyMillions } from "../../services/presentation";
import {
  getDashboardMetrics,
  getPortfolioBorrowers,
  getRecentActivity,
  getWorkspaceAlerts,
  getWorkspaceRuns,
} from "../../services/workspace";

interface DashboardPageProps {
  client: CreditFlowApiClient;
}

export function DashboardPage({ client: _client }: DashboardPageProps): JSX.Element {
  const metrics = getDashboardMetrics();
  const borrowers = getPortfolioBorrowers();
  const alerts = getWorkspaceAlerts(5);
  const runs = getWorkspaceRuns(5);
  const recentActivity = getRecentActivity(6);

  return (
    <div className="grid gap-4">
      <section className="cf-panel overflow-hidden">
        <div className="grid gap-4 px-4 py-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(340px,0.7fr)]">
          <div>
            <p className="cf-panel-kicker">Portfolio Command Center</p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-slate-100">
              Commercial credit monitoring workspace
            </h2>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-400">
              Enterprise analyst console for borrower surveillance, upload-to-underwriting execution,
              memo review, and persistent credit committee actions. The workspace is wired to the live
              backend contract while preserving seeded portfolio coverage for demo reliability.
            </p>
          </div>
          <div className="grid gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div>
              <p className="cf-data-label">Queue Snapshot</p>
              <p className="mt-1 text-sm text-slate-300">
                {runs.length} recent run(s), {alerts.length} active alert(s), {metrics.completedRuns} completed workflows.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link className="cf-button-primary" to="/underwriting">
                Upload & run
              </Link>
              <Link className="cf-button-secondary" to="/portfolio">
                Open portfolio
              </Link>
              <Link className="cf-button-secondary" to="/alerts">
                Review alerts
              </Link>
            </div>
          </div>
        </div>
      </section>

      <StatusBanner
        tone="info"
        eyebrow="Portfolio telemetry"
        title="Information-dense analyst mode enabled"
        message="All workspace views are backed by the live backend workflow for deal intake, document upload, underwriting runs, memo retrieval, and persisted analyst actions."
        meta={`${borrowers.length} borrowers in active scope`}
      />

      <section className="grid gap-4 md:grid-cols-2 2xl:grid-cols-4">
        <KpiCard
          label="Borrowers"
          value={metrics.activeBorrowers.toString()}
          detail="Names in monitored portfolio scope"
          subdetail={`${metrics.watchlistCount} on watch or monitor`}
        />
        <KpiCard
          label="Portfolio Exposure"
          value={formatCompactCurrencyMillions(metrics.totalExposureUsdMm)}
          detail="Aggregate exposure under active surveillance"
          subdetail="USD equivalent"
        />
        <KpiCard
          label="Run Queue"
          value={metrics.completedRuns.toString()}
          detail="Completed underwriting workflows"
          subdetail={`${metrics.criticEscalations} with critic escalations`}
          tone="positive"
        />
        <KpiCard
          label="Documents"
          value={metrics.monitoredDocuments.toString()}
          detail="Seeded baseline plus uploaded packet volume"
          subdetail={`${alerts.length} active workflow alerts`}
          tone="warning"
        />
      </section>

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(360px,0.75fr)]">
        <section className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Watchlist</p>
              <h3 className="cf-panel-title">Borrower surveillance table</h3>
            </div>
            <Link className="text-sm text-blue-400 hover:text-blue-300" to="/borrowers">
              View full directory
            </Link>
          </div>
          <div className="cf-panel-body">
            <WatchlistTable borrowers={borrowers.slice(0, 8)} />
          </div>
        </section>

        <div className="grid gap-4">
          <section className="cf-panel overflow-hidden">
            <div className="cf-panel-header">
              <div>
                <p className="cf-panel-kicker">Watchlist Escalations</p>
                <h3 className="cf-panel-title">Priority review queue</h3>
              </div>
              <Link className="text-sm text-blue-400 hover:text-blue-300" to="/alerts">
                Open alerts
              </Link>
            </div>
            <div className="cf-panel-body">
              {alerts.length === 0 ? (
                <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
                  No active alerts at the moment.
                </div>
              ) : (
                <ul className="grid gap-3">
                  {alerts.map((alert) => (
                    <li key={alert.alertId} className="rounded-md border border-slate-800 bg-slate-950/80 p-3">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="text-sm font-semibold text-slate-100">{alert.companyName}</p>
                          <p className="mt-1 text-sm text-slate-400">{alert.summary}</p>
                        </div>
                        <span className="cf-badge border-slate-700 bg-slate-900 text-slate-300">
                          {alert.severity}
                        </span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>

          <RecentActivityPanel
            title="Recent activity"
            items={recentActivity}
            emptyMessage="No recent activity has been recorded yet."
          />
        </div>
      </section>
    </div>
  );
}
