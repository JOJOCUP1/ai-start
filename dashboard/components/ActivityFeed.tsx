"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import type { TraceRecord } from "@/lib/types";
import { cx, hms } from "@/lib/util";
import { DecisionBadge, StatusLed } from "./badges";
import { Empty } from "./ui";

const ROW = "grid grid-cols-[16px_84px_minmax(110px,150px)_minmax(110px,160px)_96px_1fr] items-center gap-3 px-4";

function Row({ t, isNew, isLive }: { t: TraceRecord; isNew: boolean; isLive: boolean }) {
  const blocked = t.decision === "block";
  const inner = (
    <motion.div
      layout="position"
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, ease: "easeOut" }}
      className={cx(
        ROW,
        "border-b border-line/60 py-2 text-[12px]",
        t.run_id ? "cursor-pointer hover:bg-panel-2/60" : "opacity-90",
        isNew && blocked && "animate-pulse-block",
      )}
    >
      <StatusLed decision={t.decision} live={isLive} />
      <span className="tabular-nums text-muted-2">{hms(t.ts)}</span>
      <span className="truncate text-muted" title={t.agent_id}>
        {t.agent_id}
      </span>
      <span className="truncate text-ink" title={t.action}>
        {t.action}
      </span>
      <DecisionBadge decision={t.decision} />
      <span className="truncate text-muted-2" title={t.reason}>
        {t.reason}
        {!t.allowed && t.mode === "shadow" && (
          <span className="ml-1 text-amber/70">· would-block</span>
        )}
      </span>
    </motion.div>
  );

  if (!t.run_id) return inner;
  return (
    <Link href={`/trace/${encodeURIComponent(t.run_id)}`} className="block">
      {inner}
    </Link>
  );
}

export function ActivityFeed({ traces }: { traces: TraceRecord[] }) {
  // Track which trace_ids we've already shown so only genuinely-new arrivals
  // animate (calm on first load; drama reserved for new blocks).
  const seen = useRef<Set<string> | null>(null);
  const firstRender = seen.current === null;
  if (seen.current === null) seen.current = new Set();

  const newIds = new Set<string>();
  if (!firstRender) {
    for (const t of traces) if (!seen.current.has(t.trace_id)) newIds.add(t.trace_id);
  }

  useEffect(() => {
    for (const t of traces) seen.current!.add(t.trace_id);
  }, [traces]);

  const liveId = traces[0]?.trace_id;

  if (traces.length === 0) {
    return <Empty>No actions match. The feed updates live as the agent acts.</Empty>;
  }

  return (
    <div>
      <div
        className={cx(
          ROW,
          "sticky top-0 z-10 border-b border-line bg-panel/95 py-2 text-[10px] uppercase tracking-[0.18em] text-muted-2",
        )}
      >
        <span />
        <span>time</span>
        <span>agent</span>
        <span>action</span>
        <span>decision</span>
        <span>reason</span>
      </div>
      <div className="max-h-[58vh] overflow-y-auto">
        <AnimatePresence initial={false}>
          {traces.map((t) => (
            <Row
              key={t.trace_id}
              t={t}
              isNew={newIds.has(t.trace_id)}
              isLive={t.trace_id === liveId}
            />
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
