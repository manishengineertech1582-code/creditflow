import type { ReactNode } from "react";

import { cx } from "../services/presentation";

type BannerTone = "info" | "success" | "error" | "loading" | "warning";

interface StatusBannerProps {
  tone: BannerTone;
  title: string;
  message: string;
  eyebrow?: string;
  action?: ReactNode;
  details?: ReactNode;
  meta?: string;
}

export function StatusBanner({
  tone,
  title,
  message,
  eyebrow,
  action,
  details,
  meta,
}: StatusBannerProps): JSX.Element {
  const toneClassName: Record<BannerTone, string> = {
    info: "border-blue-500/30 bg-blue-500/10",
    success: "border-emerald-500/30 bg-emerald-500/10",
    error: "border-red-500/30 bg-red-500/10",
    loading: "border-slate-500/30 bg-slate-900",
    warning: "border-amber-500/30 bg-amber-500/10",
  };

  return (
    <section
      className={cx(
        "cf-panel flex flex-col gap-3 border px-4 py-3 lg:flex-row lg:items-start lg:justify-between",
        toneClassName[tone],
      )}
      role="status"
    >
      <div className="grid gap-1">
        {eyebrow ? (
          <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">
            {eyebrow}
          </p>
        ) : null}
        <p className="text-sm font-semibold text-slate-50">{title}</p>
        <p className="text-sm leading-6 text-slate-300">{message}</p>
        {details ? <div>{details}</div> : null}
      </div>
      <div className="flex flex-col items-start gap-2 text-left lg:items-end lg:text-right">
        {meta ? (
          <span className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-400">
            {meta}
          </span>
        ) : null}
        {action ? <div>{action}</div> : null}
      </div>
    </section>
  );
}
