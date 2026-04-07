import type { ClientSessionContext, HealthResponse, VersionResponse } from "../services/types";

interface TopBarProps {
  environmentLabel: string;
  health: HealthResponse | null;
  version: VersionResponse | null;
  sessionContext: ClientSessionContext;
  statusError: string | null;
  currentTime: Date;
}

function formatClock(value: Date): string {
  return new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(value);
}

export function TopBar({
  environmentLabel,
  health,
  version,
  sessionContext,
  statusError,
  currentTime,
}: TopBarProps): JSX.Element {
  return (
    <header className="sticky top-0 z-30 flex min-h-[68px] flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-bg/95 px-4 py-3 backdrop-blur lg:px-5">
      <div className="flex flex-wrap items-center gap-3">
        <div className="cf-badge border-blue-500/30 bg-blue-600/10 text-blue-300">
          {environmentLabel}
        </div>
        <div className="cf-badge border-emerald-500/30 bg-emerald-500/10 text-emerald-300">
          {statusError ? "Degraded" : health?.status ?? "Operational"}
        </div>
        <div className="rounded-md border border-slate-800 bg-panel px-3 py-2">
          <p className="cf-data-label">API Surface</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">
            {version?.api_version ?? health?.api_version ?? "v1"} / {version?.application_version ?? health?.application_version ?? "0.0.0"}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-end gap-3">
        <div className="rounded-md border border-slate-800 bg-panel px-3 py-2 text-right">
          <p className="cf-data-label">User</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{sessionContext.actorLabel}</p>
        </div>
        <div className="rounded-md border border-slate-800 bg-panel px-3 py-2 text-right">
          <p className="cf-data-label">Tenant</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">
            {sessionContext.tenantId ?? "tenant_default"}
          </p>
        </div>
        <div className="rounded-md border border-slate-800 bg-panel px-3 py-2 text-right">
          <p className="cf-data-label">Time</p>
          <p className="mt-1 text-sm font-semibold text-slate-100">{formatClock(currentTime)}</p>
        </div>
      </div>
    </header>
  );
}
