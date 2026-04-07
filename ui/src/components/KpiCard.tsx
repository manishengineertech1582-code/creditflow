interface KpiCardProps {
  label: string;
  value: string;
  detail: string;
  subdetail?: string;
  tone?: "neutral" | "positive" | "warning";
}

export function KpiCard({
  label,
  value,
  detail,
  subdetail,
  tone = "neutral",
}: KpiCardProps): JSX.Element {
  const toneClassName =
    tone === "positive"
      ? "border-emerald-500/25"
      : tone === "warning"
        ? "border-amber-500/25"
        : "border-slate-800";

  return (
    <article className={`cf-panel overflow-hidden border ${toneClassName}`}>
      <div className="cf-panel-body">
        <p className="cf-data-label">{label}</p>
        <p className="mt-3 text-3xl font-semibold tracking-tight text-slate-100">{value}</p>
        <p className="mt-2 text-sm leading-6 text-slate-300">{detail}</p>
        {subdetail ? <p className="mt-1 text-xs text-slate-500">{subdetail}</p> : null}
      </div>
    </article>
  );
}
