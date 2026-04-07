import { Link } from "react-router-dom";

import { formatDate, formatDateTime } from "../../services/presentation";
import { getWorkspaceDocuments } from "../../services/workspace";

export function DocumentsPage(): JSX.Element {
  const documents = getWorkspaceDocuments();

  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Documents</p>
          <h2 className="cf-panel-title">Document ledger</h2>
        </div>
        <Link className="text-sm text-blue-400 hover:text-blue-300" to="/underwriting">
          Upload packet
        </Link>
      </div>
      <div className="cf-panel-body">
        {documents.length === 0 ? (
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            No uploaded documents are currently registered.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="cf-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>File</th>
                  <th>Type</th>
                  <th>Version</th>
                  <th>Filing date</th>
                  <th>Uploaded</th>
                  <th>Borrower</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((document) => (
                  <tr key={document.documentId}>
                    <td>{document.companyName}</td>
                    <td>{document.fileName}</td>
                    <td>{document.documentType}</td>
                    <td>{document.documentVersion}</td>
                    <td>{formatDate(document.filingDate)}</td>
                    <td>{formatDateTime(document.uploadedAt)}</td>
                    <td>
                      <Link className="text-blue-400 hover:text-blue-300" to={`/borrowers/${document.borrowerId}`}>
                        Open borrower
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
