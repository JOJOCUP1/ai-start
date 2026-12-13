"use client";

import { useMemo } from "react";
import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { PolicyCard } from "@/components/PolicyCard";
import { TestAgainstHistory } from "@/components/TestAgainstHistory";
import { Panel } from "@/components/ui";

export default function PoliciesPage() {
  const { data: policiesResp } = usePoll(() => api.policies(), 10000);
  const { data: traces } = usePoll(() => api.traces({ limit: 1000 }), 5000);

  const policies = useMemo(() => policiesResp?.policies ?? [], [policiesResp]);

  return (
    <div className="space-y-4">
      <Panel
        title="Test Against History"
        right="the killer feature — dry-run a policy over the past"
      >
        {policies.length ? (
          <TestAgainstHistory policies={policies} traces={traces ?? []} />
        ) : (
          <p className="text-[12px] text-muted-2">Loading policies…</p>
        )}
      </Panel>

      <Panel
        title="Active Policies"
        right={
          policiesResp
            ? `mode: ${policiesResp.mode} · ${policies.length} rules`
            : "loading…"
        }
        bodyClassName="grid gap-3 md:grid-cols-2"
      >
        {policies.map((p) => (
          <PolicyCard key={p.id} policy={p} />
        ))}
      </Panel>

      <p className="text-center text-[11px] text-muted-2">
        Editing + saving policies lands with M3. Today you can inspect every rule
        (form / YAML) and dry-run changes against real history above.
      </p>
    </div>
  );
}
