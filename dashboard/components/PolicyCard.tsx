"use client";

import { useState } from "react";
import type { Policy } from "@/lib/types";
import { policyToYaml } from "@/lib/yaml";
import { cx } from "@/lib/util";
import { Pill } from "./ui";

const TYPE_TONE: Record<string, string> = {
  deny_list: "text-block border-block/40",
  allow_list: "text-teal border-teal/40",
  spend_limit: "text-amber border-amber/40",
  rate_limit: "text-muted border-line",
};

function Field({ k, v }: { k: string; v: React.ReactNode }) {
  if (v === null || v === undefined || v === "") return null;
  return (
    <div className="flex justify-between gap-4 border-b border-line/50 py-1 last:border-0">
      <span className="text-[11px] uppercase tracking-wider text-muted-2">{k}</span>
      <span className="text-right text-[12px] text-ink">{v}</span>
    </div>
  );
}

export function PolicyCard({ policy }: { policy: Policy }) {
  const [view, setView] = useState<"form" | "yaml">("form");
  const p = policy;

  return (
    <div className="hairline border-line bg-panel/60">
      <header className="flex items-center justify-between gap-2 border-b border-line px-3 py-2">
        <div className="flex items-center gap-2">
          <span
            className={cx(
              "hairline px-1.5 py-0.5 text-[10px] uppercase tracking-wider",
              TYPE_TONE[p.type] ?? "text-muted border-line",
            )}
          >
            {p.type}
          </span>
          <span className="font-display text-[13px] text-ink">{p.id}</span>
        </div>
        <div className="flex items-center gap-2">
          <Pill tone={p.severity === "critical" || p.severity === "high" ? "block" : "neutral"}>
            {p.severity}
          </Pill>
          <div className="flex">
            {(["form", "yaml"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setView(m)}
                className={cx(
                  "hairline -ml-px px-2 py-0.5 text-[10px] uppercase tracking-wider first:ml-0",
                  view === m ? "border-teal/50 bg-teal/10 text-teal" : "border-line text-muted",
                )}
              >
                {m}
              </button>
            ))}
          </div>
        </div>
      </header>

      <div className="p-3">
        {p.description && (
          <p className="mb-2 text-[12px] text-muted">{p.description}</p>
        )}
        {view === "form" ? (
          <div>
            {p.tools.length > 0 && (
              <Field k="tools" v={p.tools.join(", ")} />
            )}
            <Field k="tool" v={p.tool} />
            {p.type === "spend_limit" && (
              <>
                <Field k="amount_field" v={p.amount_field} />
                <Field k="limit" v={p.limit} />
                <Field k="window" v={p.window} />
                <Field k="on_exceed" v={p.on_exceed} />
              </>
            )}
            {p.type === "rate_limit" && (
              <>
                <Field k="max_actions" v={p.max_actions} />
                <Field k="window" v={p.window} />
                <Field k="on_exceed" v={p.on_exceed} />
              </>
            )}
          </div>
        ) : (
          <pre className="overflow-x-auto bg-bg-2 p-2 text-[12px] text-teal/90">
            {policyToYaml(p)}
          </pre>
        )}
      </div>
    </div>
  );
}
