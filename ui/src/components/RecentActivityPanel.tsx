import { Link } from "react-router-dom";

import {
  formatActivityDescription,
  formatActivityTitle,
  formatDateTime,
} from "../services/presentation";
import type { WorkspaceActivityRecord } from "../services/workspace";

interface RecentActivityPanelProps {
  title: string;
  items: WorkspaceActivityRecord[];
  emptyMessage: string;
}

export function RecentActivityPanel({
  title,
  items,
  emptyMessage,
}: RecentActivityPanelProps): JSX.Element {
  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Workflow Activity</p>
          <h3 className="cf-panel-title">{title}</h3>
        </div>
      </div>
      <div className="cf-panel-body">
        {items.length === 0 ? (
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            {emptyMessage}
          </div>
        ) : (
          <ul className="grid gap-3">
            {items.map((item) => (
              <li key={item.activityId} className="grid gap-2 border-b border-slate-800 pb-3 last:border-b-0 last:pb-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                      {item.kind}
                    </p>
                    <p className="mt-1 text-sm text-slate-100">
                      {item.route ? (
                        <Link to={item.route}>{formatActivityTitle(item.title)}</Link>
                      ) : (
                        formatActivityTitle(item.title)
                      )}
                    </p>
                  </div>
                  <span className="text-xs text-slate-500">{formatDateTime(item.timestamp)}</span>
                </div>
                <p className="text-sm text-slate-400">{formatActivityDescription(item.description)}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
