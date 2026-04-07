import { Link } from "react-router-dom";

import { formatDateTime } from "../../services/presentation";
import { getWorkspaceAlerts } from "../../services/workspace";

export function AlertsPage(): JSX.Element {
  const alerts = getWorkspaceAlerts();

  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Alerts</p>
          <h2 className="cf-panel-title">Watchlist and critic escalation queue</h2>
        </div>
      </div>
      <div className="cf-panel-body">
        {alerts.length === 0 ? (
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            No active alerts are currently open.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="cf-table">
              <thead>
                <tr>
                  <th>Borrower</th>
                  <th>Alert</th>
                  <th>Severity</th>
                  <th>Timestamp</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {alerts.map((alert) => (
                  <tr key={alert.alertId}>
                    <td>{alert.companyName}</td>
                    <td>{alert.summary}</td>
                    <td>{alert.severity}</td>
                    <td>{formatDateTime(alert.timestamp)}</td>
                    <td>
                      <Link className="text-blue-400 hover:text-blue-300" to={alert.route}>
                        Open
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
