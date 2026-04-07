import { Link } from "react-router-dom";

import { formatDateTime, formatRiskRating } from "../../services/presentation";
import { getWorkspaceRuns } from "../../services/workspace";

export function RunsPage(): JSX.Element {
  const runs = getWorkspaceRuns();

  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Runs</p>
          <h2 className="cf-panel-title">Underwriting workflow ledger</h2>
        </div>
        <Link className="text-sm text-blue-400 hover:text-blue-300" to="/underwriting">
          Launch new run
        </Link>
      </div>
      <div className="cf-panel-body">
        {runs.length === 0 ? (
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            No underwriting runs have been recorded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="cf-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Deal</th>
                  <th>Status</th>
                  <th>Indicative Rating</th>
                  <th>Critic</th>
                  <th>Completed</th>
                  <th>Open</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr key={run.workflowId}>
                    <td>{run.companyName}</td>
                    <td>{run.dealName}</td>
                    <td>{run.status}</td>
                    <td>{formatRiskRating(run.riskRatingRecommendation)}</td>
                    <td>{run.criticIssueCount}</td>
                    <td>{formatDateTime(run.completedAt)}</td>
                    <td>
                      <Link className="text-blue-400 hover:text-blue-300" to={`/memos/${run.memoId}`}>
                        Memo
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
