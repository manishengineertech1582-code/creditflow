import { useRef, useState } from "react";

import type { DocumentType } from "../services/types";

export interface PendingUploadFile {
  draftId: string;
  file: File;
  documentType: DocumentType;
  documentVersion: string;
  filingDate: string;
}

interface UploadDropzoneProps {
  files: PendingUploadFile[];
  disabled?: boolean;
  onFilesAdded: (files: File[]) => void;
  onFieldChange: (
    draftId: string,
    field: "documentType" | "documentVersion" | "filingDate",
    value: string,
  ) => void;
  onRemoveFile: (draftId: string) => void;
  onLoadDemoPacket: () => void;
}

function formatSize(file: File): string {
  const kb = file.size / 1024;
  if (kb >= 1024) {
    return `${(kb / 1024).toFixed(1)} MB`;
  }
  return `${Math.max(1, Math.round(kb))} KB`;
}

export function UploadDropzone({
  files,
  disabled = false,
  onFilesAdded,
  onFieldChange,
  onRemoveFile,
  onLoadDemoPacket,
}: UploadDropzoneProps): JSX.Element {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState<boolean>(false);

  return (
    <section className="cf-panel overflow-hidden">
      <div className="cf-panel-header">
        <div>
          <p className="cf-panel-kicker">Document Intake</p>
          <h3 className="cf-panel-title">Upload & stage supporting documents</h3>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className="cf-button-secondary"
            onClick={onLoadDemoPacket}
            disabled={disabled}
          >
            Load demo packet
          </button>
          <button type="button" className="cf-button-primary" onClick={() => inputRef.current?.click()} disabled={disabled}>
            Select files
          </button>
        </div>
      </div>
      <div
        className={`m-4 rounded-xl border border-dashed px-4 py-6 transition ${
          isDragging
            ? "border-blue-500 bg-blue-500/10"
            : "border-slate-700 bg-slate-950/70"
        }`}
        onDragOver={(event) => {
          event.preventDefault();
          if (disabled) {
            return;
          }
          setIsDragging(true);
        }}
        onDragLeave={(event) => {
          event.preventDefault();
          if (disabled) {
            setIsDragging(false);
            return;
          }
          setIsDragging(false);
        }}
        onDrop={(event) => {
          event.preventDefault();
          if (disabled) {
            setIsDragging(false);
            return;
          }
          setIsDragging(false);
          const droppedFiles = Array.from(event.dataTransfer.files ?? []);
          if (droppedFiles.length > 0) {
            onFilesAdded(droppedFiles);
          }
        }}
      >
        <p className="text-base font-semibold text-slate-100">Drag and drop borrower files here</p>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
          Credit agreements, quarterly packages, compliance certificates, and market updates all route through the live backend upload boundary.
        </p>
        <input
          ref={inputRef}
          type="file"
          aria-label="Select files"
          hidden
          disabled={disabled}
          multiple
          onChange={(event) => {
            const selectedFiles = Array.from(event.target.files ?? []);
            if (selectedFiles.length > 0) {
              onFilesAdded(selectedFiles);
            }
            event.currentTarget.value = "";
          }}
        />
      </div>
      {files.length === 0 ? (
        <div className="px-4 pb-4">
          <div className="rounded-md border border-dashed border-slate-800 bg-slate-950/70 px-3 py-4 text-sm text-slate-400">
            No files staged yet. Add a live file or load the deterministic demo packet.
          </div>
        </div>
      ) : (
        <div className="grid gap-3 px-4 pb-4">
          {files.map((file) => (
            <article
              key={file.draftId}
              className="grid gap-3 rounded-lg border border-slate-800 bg-slate-950/80 p-3 xl:grid-cols-[minmax(0,1.5fr)_minmax(140px,0.7fr)_120px_160px_auto]"
            >
              <div className="grid gap-1">
                <strong className="text-sm font-semibold text-slate-100">{file.file.name}</strong>
                <span className="text-xs text-slate-500">{formatSize(file.file)}</span>
              </div>
              <label className="grid gap-1">
                <span className="cf-data-label">Type</span>
                <select
                  className="cf-input"
                  value={file.documentType}
                  disabled={disabled}
                  onChange={(event) => onFieldChange(file.draftId, "documentType", event.target.value)}
                >
                  <option value="credit_agreement">Credit agreement</option>
                  <option value="audited_financials">Audited financials</option>
                  <option value="management_presentation">Management presentation</option>
                  <option value="compliance_certificate">Compliance certificate</option>
                  <option value="market_report">Market report</option>
                  <option value="other">Other</option>
                </select>
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Version</span>
                <input
                  className="cf-input"
                  value={file.documentVersion}
                  disabled={disabled}
                  onChange={(event) => onFieldChange(file.draftId, "documentVersion", event.target.value)}
                />
              </label>
              <label className="grid gap-1">
                <span className="cf-data-label">Filing Date</span>
                <input
                  className="cf-input"
                  type="date"
                  value={file.filingDate}
                  disabled={disabled}
                  onChange={(event) => onFieldChange(file.draftId, "filingDate", event.target.value)}
                />
              </label>
              <button
                type="button"
                className="cf-button-ghost border border-slate-700"
                onClick={() => onRemoveFile(file.draftId)}
                disabled={disabled}
              >
                Remove
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
