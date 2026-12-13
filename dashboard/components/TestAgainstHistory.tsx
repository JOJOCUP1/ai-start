"use client";

import { useMemo, useState } from "react";
import type { Policy, TraceRecord } from "@/lib/types";
import { testPolicy, type DrySummary } from "@/lib/policyEval";
import { cx, hms } from "@/lib/util";
import { DecisionBadge } from "./badges";

export function TestAgainstHistory({
  policies,
  traces,
}: {
  policies: Policy[];
  traces: TraceRecord[];
}) {
  const [selected, setSelected] = useState<string>(policies[0]?.id ?? "");
  const [result, setResult] = useState<DrySummary | null>(null);
  const [onlyChanged, setOnlyChanged] = useState(true);

  const policy = useMemo(
    () => policies.find((p) => p.id === selected) ?? null,
    [policies, selected],
  );

  const run = () => {
    if (policy) setResult(testPolicy(policy, traces));
  };

  const rows = useMemo(() => {
    if (!result) return [];
    return onlyChanged ? result.verdicts.filter((v) => v.changed) : result.verdicts;
  }, [result, onlyChanged]);

  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <select
          value={selected}
          onChange={(e) => {
            setSelected(e.target.value);
            setResult(null);
          }}
          className="hairline border-line bg-panel-2 px-2 py-1 text-[12px] text-ink focus:border-teal"
        >
          {policies.map((p) => (
            <option key={p.id} value={p.id}>
              {p.id} ({p.type})
            </option>
          ))}
        </select>
        <button
          onClick={run}
          disabled={!policy}
          className="hairline border-teal/50 bg-teal/10 px-3 py-1 text-[11px] uppercase tracking-wider text-teal hover:bg-teal/20 disabled:opacity-40"
        >
          ▷ Run against {traces.length} traces
        </button>
        <span className="text-[11px] text-muted-2">
          dry-run · re-evaluates history client-side, changes nothing
        </span>
      </div>

      {result && (
        <div className="mt-3">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Stat label="would allow" value={result.allow} tone="allow" />
            <Stat label="would block" value={result.block} tone="block" />
            <Stat label="would hold" value={result.needs_approval} tone="amber" />
            <Stat label="changed" value={result.changed} tone="teal" />
          </div>

          <label className="mt-3 flex items-center gap-2 text-[11px] text-muted">
            <input
              type="checkbox"
              checked={onlyChanged}
              onChange={(e) => setOnlyChanged(e.target.checked)}
            />
            show only rows this policy would change ({result.changed})
          </label>

          <div className="mt-2 max-h-[40vh] overflow-y-auto hairline border-line">
            {rows.length === 0 ? (
              <div className="px-3 py-6 text-center text-[12px] text-muted-2">
                {onlyChanged
                  ? "This policy would not change any recorded verdict."
                  : "No traces."}
              </div>
            ) : (
              rows.map((v) => (
                <div
                  key={v.trace.trace_id}
                  className="grid grid-cols-[80px_minmax(120px,1fr)_auto_auto] items-center gap-3 border-b border-line/50 px-3 py-1.5 text-[12px]"
                >
                  <span className="tabular-nums text-muted-2">{hms(v.trace.ts)}</span>
                  <span className="truncate text-ink">{v.trace.action}</span>
                  <div className="flex items-center gap-1.5">
                    <DecisionBadge decision={v.trace.decision} />
                    {v.changed && <span className="text-muted-2">→</span>}
                    {v.changed && <DecisionBadge decision={v.verdict} />}
                  </div>
                  <span className="hidden truncate text-muted-2 md:block" title={v.reason}>
                    {v.reason}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: "allow" | "block" | "amber" | "teal";
}) {
  const tones = {
    allow: "text-allow",
    block: "text-block",
    amber: "text-amber",
    teal: "text-teal",
  };
  return (
    <div className="hairline border-line bg-panel/60 px-3 py-2">
      <div className={cx("font-display text-[20px] leading-none", tones[tone])}>{value}</div>
      <div className="mt-1 text-[10px] uppercase tracking-wider text-muted-2">{label}</div>
    </div>
  );
}
