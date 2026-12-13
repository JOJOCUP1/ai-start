"use client";

import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { HashChainViz } from "@/components/HashChainViz";
import { Panel } from "@/components/ui";
import { cx } from "@/lib/util";

export default function AuditPage() {
  const { data: verify, refresh } = usePoll(() => api.verify(), 5000);
  const { data: traces } = usePoll(() => api.traces({ limit: 1000 }), 5000);

  const ok = verify?.ok ?? null;

  return (
    <div className="space-y-4">
      <div
        className={cx(
          "hairline p-6",
          ok === null
            ? "border-line bg-panel/60"
            : ok
              ? "border-allow/40 bg-allow/5"
              : "border-block/60 bg-block/10",
        )}
      >
        <div className="flex items-center gap-4">
          <div
            className={cx(
              "grid h-14 w-14 place-items-center hairline text-[28px]",
              ok ? "border-allow/50 text-allow" : ok === false ? "border-block/60 text-block" : "border-line text-muted",
            )}
          >
            {ok === null ? "…" : ok ? "✓" : "✗"}
          </div>
          <div>
            <div
              className={cx(
                "font-display text-[20px] uppercase tracking-[0.12em]",
                ok ? "text-allow" : ok === false ? "text-block" : "text-muted",
              )}
            >
              {ok === null
                ? "Verifying…"
                : ok
                  ? "Chain Verified"
                  : "Tampering Detected"}
            </div>
            <div className="mt-1 text-[12px] text-muted">
              {verify
                ? ok
                  ? `${verify.count} records hash-chained end to end. The log has not been altered.`
                  : `${verify.detail}`
                : "Recomputing the SHA-256 hash chain…"}
            </div>
          </div>
          <button
            onClick={() => refresh()}
            className="ml-auto hairline border-line px-3 py-1.5 text-[11px] uppercase tracking-wider text-muted hover:text-ink"
          >
            ↻ re-verify
          </button>
        </div>
      </div>

      <Panel
        title="Hash Chain"
        right="each record signs the previous one (prev_hash → hash)"
      >
        {traces && traces.length ? (
          <HashChainViz traces={traces} verify={verify ?? null} />
        ) : (
          <p className="text-[12px] text-muted-2">No records yet.</p>
        )}
      </Panel>

      <p className="text-center text-[11px] text-muted-2">
        This is the compliance guarantee: altering, reordering, or deleting any
        record breaks every hash after it — and this screen will show exactly
        where.
      </p>
    </div>
  );
}
