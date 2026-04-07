import { Link } from "react-router-dom";

import { getPortfolioBorrowers } from "../../services/workspace";

export function BorrowersPage(): JSX.Element {
  const borrowers = getPortfolioBorrowers();

  return (
    <div className="grid gap-4">
      <section className="cf-panel overflow-hidden">
        <div className="cf-panel-header">
          <div>
            <p className="cf-panel-kicker">Borrowers</p>
            <h2 className="cf-panel-title">Borrower directory</h2>
          </div>
        </div>
        <div className="grid gap-3 p-4 md:grid-cols-2 2xl:grid-cols-3">
          {borrowers.map((borrower) => (
            <Link
              key={borrower.borrowerId}
              to={`/borrowers/${borrower.borrowerId}`}
              className="rounded-lg border border-slate-800 bg-panel p-4 transition hover:border-blue-500/40 hover:bg-slate-900"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-slate-100">{borrower.companyName}</p>
                  <p className="mt-1 text-xs text-slate-500">{borrower.sponsorName}</p>
                </div>
                <span className="cf-badge border-slate-700 bg-slate-950 text-slate-300">
                  {borrower.latestRiskRating}
                </span>
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm text-slate-400">
                <div>
                  <p className="cf-data-label">Watch</p>
                  <p className="mt-1 text-slate-200">{borrower.watchStatus}</p>
                </div>
                <div>
                  <p className="cf-data-label">Docs</p>
                  <p className="mt-1 text-slate-200">{borrower.documentCount}</p>
                </div>
                <div>
                  <p className="cf-data-label">Leverage</p>
                  <p className="mt-1 text-slate-200">{borrower.leverageRatio.toFixed(1)}x</p>
                </div>
                <div>
                  <p className="cf-data-label">DSCR</p>
                  <p className="mt-1 text-slate-200">{borrower.dscr.toFixed(1)}x</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
