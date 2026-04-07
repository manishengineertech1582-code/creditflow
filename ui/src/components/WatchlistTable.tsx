import { Link } from "react-router-dom";

import { formatCurrencyMillions, formatRiskRating } from "../services/presentation";
import type { PortfolioBorrowerView } from "../services/workspace";

interface WatchlistTableProps {
  borrowers: PortfolioBorrowerView[];
}

export function WatchlistTable({ borrowers }: WatchlistTableProps): JSX.Element {
  return (
    <div className="overflow-x-auto">
      <table className="cf-table">
        <thead>
          <tr>
            <th>Borrower</th>
            <th>Sponsor</th>
            <th>Rating</th>
            <th>Watch</th>
            <th>Exposure</th>
            <th>Leverage</th>
            <th>DSCR</th>
            <th>Documents</th>
            <th>Latest run</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {borrowers.map((borrower) => (
            <tr key={borrower.borrowerId}>
              <td>
                <Link to={`/borrowers/${borrower.borrowerId}`} className="grid gap-1">
                  <strong className="text-sm font-semibold text-slate-100">{borrower.companyName}</strong>
                  <span className="text-xs text-slate-500">{borrower.facilityLabel}</span>
                </Link>
              </td>
              <td className="text-sm text-slate-300">{borrower.sponsorName}</td>
              <td className="font-mono text-sm text-slate-100">{formatRiskRating(borrower.latestRiskRating)}</td>
              <td>
                <span
                  className={`cf-badge ${
                    borrower.watchStatus === "Stable"
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                      : borrower.watchStatus === "Monitor"
                        ? "border-amber-500/30 bg-amber-500/10 text-amber-300"
                        : "border-red-500/30 bg-red-500/10 text-red-300"
                  }`}
                >
                  {borrower.watchStatus}
                </span>
              </td>
              <td>{formatCurrencyMillions(borrower.exposureUsdMm)}</td>
              <td>{borrower.leverageRatio.toFixed(1)}x</td>
              <td>{borrower.dscr.toFixed(1)}x</td>
              <td>{borrower.documentCount}</td>
              <td className="text-sm text-slate-300">{borrower.latestRunStatus ?? "No run recorded"}</td>
              <td>
                <div className="flex flex-col gap-1 text-sm">
                  <Link className="text-blue-400 hover:text-blue-300" to={`/underwriting?borrowerId=${borrower.borrowerId}`}>
                    Run
                  </Link>
                  {borrower.latestMemoId ? (
                    <Link className="text-slate-300 hover:text-slate-100" to={`/memos/${borrower.latestMemoId}`}>
                      Review
                    </Link>
                  ) : null}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
