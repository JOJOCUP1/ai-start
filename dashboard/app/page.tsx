"use client";

import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { MetricStrip } from "@/components/MetricStrip";
import { ActivityFeed } from "@/components/ActivityFeed";
import { Filters, type FilterState } from "@/components/Filters";
import { Panel } from "@/components/ui";

export default function LiveActivityPage() {
  const { data, error } = usePoll(() => api.traces({ limit: 300 }), 2000);
  const [filters, setFilters] = useState<FilterState>({
    agent: "",
    decision: "all",
    action: "",
  });

  const traces = useMemo(() => data ?? [], [data]);

  const agents = useMemo(
    () => Array.from(new Set(traces.map((t) => t.agent_id))).sort(),
    [traces],
  );

  const filtered = useMemo(
    () =>
      traces.filter(
        (t) =>
          (filters.decision === "all" || t.decision === filters.decision) &&
          (!filters.agent || t.agent_id === filters.agent) &&
          (!filters.action || t.action.toLowerCase().includes(filters.action.toLowerCase())),
      ),
    [traces, filters],
  );

  return (
    <div className="space-y-4">
      <MetricStrip traces={traces} />

      <Panel
        title="Live Activity"
        right={
          <span className="flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 rounded-full bg-teal animate-blink" />
            streaming · 2s
          </span>
        }
        bodyClassName="p-0"
      >
        <div className="border-b border-line px-4 py-2.5">
          <Filters value={filters} onChange={setFilters} agents={agents} />
        </div>
        {error && !data ? (
          <div className="px-4 py-10 text-center text-[12px] text-block">
            Can&apos;t reach the engine at {api.base}. Start it with{" "}
            <span className="text-ink">atr-engine</span> and this feed will come alive.
          </div>
        ) : (
          <ActivityFeed traces={filtered} />
        )}
      </Panel>

      <p className="text-center text-[11px] text-muted-2">
        Click any row to open its run timeline · green = allowed · amber = needs
        approval · red = blocked
      </p>
    </div>
  );
}
