import { NavLink } from "react-router-dom";

import { formatDateTime } from "../services/presentation";
import type { PortfolioBorrowerView, WorkspaceActivityRecord } from "../services/workspace";

interface SidebarProps {
  selectedBorrower: PortfolioBorrowerView | null;
  latestMemoRoute: string | null;
  recentActivity: WorkspaceActivityRecord[];
}

function navLinkClassName({ isActive }: { isActive: boolean }): string {
  return [
    "flex items-center justify-between rounded-md border px-3 py-2 text-sm transition",
    isActive
      ? "border-blue-500/50 bg-blue-500/10 text-slate-100"
      : "border-transparent text-slate-400 hover:border-slate-700 hover:bg-slate-900 hover:text-slate-100",
  ].join(" ");
}

export function Sidebar({
  selectedBorrower,
  latestMemoRoute,
  recentActivity,
}: SidebarProps): JSX.Element {
  return (
    <aside className="flex h-auto flex-col border-b border-slate-800 bg-shell lg:h-screen lg:border-b-0 lg:border-r">
      <div className="border-b border-slate-800 px-4 py-4">
        <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-blue-400">
          CreditFlow Intelligence Platform
        </p>
        <h1 className="mt-2 text-lg font-semibold text-slate-100">Credit Analytics Workspace</h1>
        <p className="mt-2 text-sm leading-5 text-slate-400">
          Bloomberg-style underwriting, memo review, and portfolio monitoring console.
        </p>
      </div>

      <nav className="grid gap-1 border-b border-slate-800 px-3 py-3" aria-label="Primary">
        <NavLink to="/" end className={navLinkClassName}>
          <span>Dashboard</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">01</span>
        </NavLink>
        <NavLink to="/portfolio" className={navLinkClassName}>
          <span>Portfolio</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">02</span>
        </NavLink>
        <NavLink to="/borrowers" className={navLinkClassName}>
          <span>Borrowers</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">03</span>
        </NavLink>
        <NavLink to="/runs" className={navLinkClassName}>
          <span>Runs</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">04</span>
        </NavLink>
        <NavLink to="/documents" className={navLinkClassName}>
          <span>Documents</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">05</span>
        </NavLink>
        <NavLink to="/alerts" className={navLinkClassName}>
          <span>Alerts</span>
          <span className="text-[10px] uppercase tracking-[0.18em] text-slate-500">06</span>
        </NavLink>
      </nav>

      <div className="grid gap-3 border-b border-slate-800 px-3 py-3">
        <div className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Focus Borrower</p>
              <h2 className="cf-panel-title">Active review context</h2>
            </div>
            {latestMemoRoute ? (
              <NavLink to={latestMemoRoute} className="text-xs text-blue-400 hover:text-blue-300">
                Resume memo
              </NavLink>
            ) : null}
          </div>
          <div className="cf-panel-body">
            {selectedBorrower ? (
              <div className="grid gap-3">
                <div>
                  <p className="text-sm font-semibold text-slate-100">{selectedBorrower.companyName}</p>
                  <p className="mt-1 text-xs text-slate-400">{selectedBorrower.facilityLabel}</p>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs text-slate-400">
                  <div>
                    <p className="cf-data-label">Rating</p>
                    <p className="mt-1 text-sm font-semibold text-slate-100">
                      {selectedBorrower.latestRiskRating}
                    </p>
                  </div>
                  <div>
                    <p className="cf-data-label">Watch</p>
                    <p className="mt-1 text-sm font-semibold text-slate-100">
                      {selectedBorrower.watchStatus}
                    </p>
                  </div>
                  <div>
                    <p className="cf-data-label">Docs</p>
                    <p className="mt-1 text-sm font-semibold text-slate-100">
                      {selectedBorrower.documentCount}
                    </p>
                  </div>
                  <div>
                    <p className="cf-data-label">Critic</p>
                    <p className="mt-1 text-sm font-semibold text-slate-100">
                      {selectedBorrower.latestCriticIssueCount}
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-sm text-slate-400">No borrower is currently selected.</p>
            )}
          </div>
        </div>

        <div className="cf-panel overflow-hidden">
          <div className="cf-panel-header">
            <div>
              <p className="cf-panel-kicker">Recent Activity</p>
              <h2 className="cf-panel-title">Workspace feed</h2>
            </div>
          </div>
          <div className="cf-panel-body">
            {recentActivity.length === 0 ? (
              <p className="text-sm text-slate-400">No recent workflow activity yet.</p>
            ) : (
              <ul className="grid gap-3">
                {recentActivity.map((item) => (
                  <li key={item.activityId} className="border-b border-slate-800 pb-3 last:border-b-0 last:pb-0">
                    <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                      {item.kind}
                    </p>
                    <p className="mt-1 text-sm text-slate-200">{item.title}</p>
                    <p className="mt-1 text-xs text-slate-500">{formatDateTime(item.timestamp)}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </aside>
  );
}
