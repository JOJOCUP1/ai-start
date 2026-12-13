"use client";

import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { cx } from "@/lib/util";
import type { TraceRecord } from "@/lib/types";

function Metric({
  label,
  value,
  tone = "ink",
  sub,
}: {
  label: string;
  value: string | number;
  tone?: "ink" | "allow" | "block" | "amber" | "teal";
  sub?: string;
}) {
  const tones: Record<string, string> = {
    ink: "text-ink",
    allow: "text-allow",
    block: "text-block",
    amber: "text-amber",
    teal: "text-teal",
  };
  return (
    <div className="hairline border-line bg-panel/70 px-4 py-3">
      <div className="text-[10px] uppercase tracking-[0.2em] text-muted-2">{label}</div>
      <div className={cx("mt-1 font-display text-[26px] leading-none", tones[tone])}>
        {value}
      </div>
      {sub && <div className="mt-1 text-[10px] uppercase tracking-wider text-muted-2">{sub}</div>}
    </div>
  );
}

export function MetricStrip({ traces }: { traces: TraceRecord[] }) {
  const { data: verify } = usePoll(() => api.verify(), 3000);
  const { data: pending } = usePoll(() => api.approvals("pending"), 3000);

  const blocked = traces.filter((t) => t.decision === "block").length;
  const total = verify?.count ?? traces.length;

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
      <Metric label="Actions" value={total} sub="recorded" />
      <Metric label="Blocked" value={blocked} tone={blocked ? "block" : "ink"} sub="in view" />
      <Metric
        label="Pending"
        value={pending?.length ?? 0}
        tone={(pending?.length ?? 0) > 0 ? "amber" : "ink"}
        sub="approvals"
      />
      <Metric
        label="Audit Chain"
        value={verify ? (verify.ok ? "VERIFIED" : "TAMPERED") : "…"}
        tone={verify ? (verify.ok ? "allow" : "block") : "ink"}
        sub={verify ? `${verify.count} records` : ""}
      />
    </div>
  );
}
