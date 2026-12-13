"use client";

import type { TraceRecord, VerifyResponse } from "@/lib/types";
import { cx, shortHash } from "@/lib/util";

/**
 * Compact hash-chain visualization. Each node is a record linking prev_hash ->
 * hash; the column reads top-to-bottom. If the engine reports a break, the
 * offending seq (and everything after) is shown as compromised.
 */
export function HashChainViz({
  traces,
  verify,
}: {
  traces: TraceRecord[];
  verify: VerifyResponse | null;
}) {
  const asc = [...traces].sort((a, b) => a.seq - b.seq);
  const brokenAt = verify?.broken_at_seq ?? null;

  // Keep it readable: show head + tail when long.
  const MAX = 14;
  let shown = asc;
  let elided = 0;
  if (asc.length > MAX) {
    const head = asc.slice(0, 7);
    const tail = asc.slice(asc.length - 7);
    elided = asc.length - 14;
    shown = [...head, ...tail];
  }

  return (
    <div className="font-mono">
      {shown.map((t, i) => {
        const compromised = brokenAt != null && t.seq >= brokenAt;
        const isBreak = brokenAt != null && t.seq === brokenAt;
        const insertEllipsis = elided > 0 && i === 7;
        return (
          <div key={t.trace_id}>
            {insertEllipsis && (
              <div className="py-1 pl-[7px] text-[11px] text-muted-2">
                ⋮ {elided} more records
              </div>
            )}
            <div className="relative pl-6">
              {i < shown.length - 1 && (
                <span
                  className={cx(
                    "absolute left-[6px] top-4 h-full w-px",
                    compromised ? "bg-block/50" : "bg-allow/40",
                  )}
                />
              )}
              <span
                className={cx(
                  "absolute left-0 top-2 h-3 w-3 rounded-full border",
                  compromised
                    ? "border-block bg-block/30"
                    : "border-allow bg-allow/30",
                )}
              />
              <div
                className={cx(
                  "mb-1.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 hairline px-2.5 py-1 text-[11px]",
                  isBreak
                    ? "border-block bg-block/10"
                    : compromised
                      ? "border-block/30"
                      : "border-line bg-panel/50",
                )}
              >
                <span className="tabular-nums text-muted-2">seq {t.seq}</span>
                <span className="text-ink">{t.action}</span>
                <span className="ml-auto text-muted-2">
                  prev <span className="text-muted">{shortHash(t.prev_hash, 8)}</span>
                  <span className="mx-1 text-muted-2">→</span>
                  <span className={compromised ? "text-block" : "text-allow"}>
                    {shortHash(t.hash, 8)}
                  </span>
                </span>
                {isBreak && (
                  <span className="w-full text-block">⚠ chain breaks here — record altered or removed</span>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
