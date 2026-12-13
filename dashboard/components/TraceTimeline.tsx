"use client";

import type { IntentContract, TraceRecord } from "@/lib/types";
import { cx, hmsMs } from "@/lib/util";
import { DecisionBadge } from "./badges";
import { JsonBlock } from "./JsonBlock";
import { Panel, Pill } from "./ui";

const DOT: Record<string, string> = {
  allow: "border-allow bg-allow/20",
  block: "border-block bg-block/20",
  needs_approval: "border-amber bg-amber/20",
};

export function IntentHeader({ intent }: { intent: IntentContract | null }) {
  if (!intent) {
    return (
      <Panel title="Intent Contract">
        <p className="text-[12px] text-muted-2">
          No Intent Contract was registered for this run — actions ran without a
          declared scope.
        </p>
      </Panel>
    );
  }
  return (
    <Panel
      title="Intent Contract"
      right={<span className="uppercase tracking-wider">{intent.status}</span>}
    >
      <div className="space-y-3">
        <div>
          <div className="text-[10px] uppercase tracking-[0.2em] text-muted-2">Goal</div>
          <div className="mt-1 text-[13px] text-ink">{intent.goal}</div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[10px] uppercase tracking-[0.2em] text-muted-2">Scope</span>
          {intent.allowed_tools.length ? (
            intent.allowed_tools.map((t) => (
              <Pill key={t} tone="teal">
                {t}
              </Pill>
            ))
          ) : (
            <span className="text-[12px] text-muted-2">unrestricted</span>
          )}
        </div>
        <div className="flex flex-wrap gap-x-6 gap-y-1 text-[11px] text-muted-2">
          <span>agent: <span className="text-muted">{intent.agent_id}</span></span>
          <span>run: <span className="text-muted">{intent.run_id}</span></span>
          <span>created: <span className="text-muted">{intent.created_at}</span></span>
        </div>
      </div>
    </Panel>
  );
}

export function TraceTimeline({ steps }: { steps: TraceRecord[] }) {
  if (steps.length === 0) {
    return <p className="text-[12px] text-muted-2">No steps recorded for this run.</p>;
  }
  return (
    <ol className="relative">
      {steps.map((s, i) => (
        <li key={s.trace_id} className="relative pl-8">
          {/* connector line */}
          {i < steps.length - 1 && (
            <span className="absolute left-[7px] top-5 h-full w-px bg-line" />
          )}
          <span
            className={cx(
              "absolute left-0 top-3 grid h-4 w-4 place-items-center rounded-full border",
              DOT[s.decision],
            )}
          >
            <span className="text-[8px] text-ink">{i + 1}</span>
          </span>

          <div className="mb-3 hairline border-line bg-panel/60 p-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-display text-[13px] text-ink">{s.action}</span>
              <DecisionBadge decision={s.decision} />
              <span className="ml-auto tabular-nums text-[11px] text-muted-2">
                seq {s.seq} · {hmsMs(s.ts)}
              </span>
            </div>

            <div className="mt-2">
              <JsonBlock data={s.parameters} />
            </div>

            <div className="mt-2 text-[12px] text-muted">{s.reason}</div>

            {s.matched_policies.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {s.matched_policies.map((m, k) => (
                  <span
                    key={k}
                    className={cx(
                      "hairline px-1.5 py-0.5 text-[10px] uppercase tracking-wider",
                      m.decision === "block"
                        ? "border-block/40 text-block"
                        : m.decision === "needs_approval"
                          ? "border-amber/40 text-amber"
                          : "border-line text-muted",
                    )}
                    title={m.reason}
                  >
                    {m.type}:{m.policy_id}
                  </span>
                ))}
              </div>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
