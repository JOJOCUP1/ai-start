"use client";

import { cx } from "@/lib/util";

export interface FilterState {
  agent: string;
  decision: string;
  action: string;
}

const inputCls =
  "hairline border-line bg-panel-2 px-2 py-1 text-[12px] text-ink placeholder:text-muted-2 focus:border-teal";

export function Filters({
  value,
  onChange,
  agents,
}: {
  value: FilterState;
  onChange: (next: FilterState) => void;
  agents: string[];
}) {
  const set = (patch: Partial<FilterState>) => onChange({ ...value, ...patch });
  const active = value.agent || value.decision !== "all" || value.action;

  return (
    <div className="flex flex-wrap items-center gap-2">
      <select
        value={value.agent}
        onChange={(e) => set({ agent: e.target.value })}
        className={inputCls}
      >
        <option value="">all agents</option>
        {agents.map((a) => (
          <option key={a} value={a}>
            {a}
          </option>
        ))}
      </select>

      <div className="flex">
        {["all", "allow", "needs_approval", "block"].map((d) => (
          <button
            key={d}
            onClick={() => set({ decision: d })}
            className={cx(
              "hairline -ml-px px-2.5 py-1 text-[11px] uppercase tracking-wider first:ml-0",
              value.decision === d
                ? d === "block"
                  ? "border-block/50 bg-block/10 text-block"
                  : d === "allow"
                    ? "border-allow/40 bg-allow/10 text-allow"
                    : d === "needs_approval"
                      ? "border-amber/40 bg-amber/10 text-amber"
                      : "border-teal/50 bg-teal/10 text-teal"
                : "border-line text-muted hover:text-ink",
            )}
          >
            {d === "needs_approval" ? "approval" : d}
          </button>
        ))}
      </div>

      <input
        value={value.action}
        onChange={(e) => set({ action: e.target.value })}
        placeholder="filter action…"
        className={cx(inputCls, "w-36")}
      />

      {active && (
        <button
          onClick={() => onChange({ agent: "", decision: "all", action: "" })}
          className="px-2 py-1 text-[11px] uppercase tracking-wider text-muted-2 hover:text-ink"
        >
          clear ✕
        </button>
      )}
    </div>
  );
}
