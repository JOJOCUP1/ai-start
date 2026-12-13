"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { IntentHeader, TraceTimeline } from "@/components/TraceTimeline";
import { Panel } from "@/components/ui";

export default function TraceViewerPage() {
  const params = useParams<{ runId: string }>();
  const runId = decodeURIComponent(params.runId);

  const { data: steps } = usePoll(() => api.trace(runId), 3000);
  const { data: intent } = usePoll(
    () => api.intent(runId).catch(() => null),
    10000,
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <Link href="/" className="text-[12px] text-muted hover:text-ink">
          ← back to live activity
        </Link>
        <span className="text-[11px] uppercase tracking-wider text-muted-2">
          run {runId}
        </span>
      </div>

      <IntentHeader intent={intent ?? null} />

      <Panel
        title="Run Timeline"
        right={steps ? `${steps.length} steps` : "loading…"}
      >
        {steps ? (
          <TraceTimeline steps={steps} />
        ) : (
          <p className="text-[12px] text-muted-2">Loading run…</p>
        )}
      </Panel>
    </div>
  );
}
