"use client";

import { useState } from "react";
import type { Approval } from "@/lib/types";
import { api } from "@/lib/api";
import { cx, relTime } from "@/lib/util";
import { Pill } from "./ui";

export function ApprovalCard({
  approval,
  onResolved,
}: {
  approval: Approval;
  onResolved?: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const a = approval;
  const pending = a.status === "pending";

  const resolve = async (decision: "approve" | "reject") => {
    setBusy(true);
    try {
      await api.approve({ approval_id: a.approval_id, decision, approver: "dashboard" });
      onResolved?.();
    } finally {
      setBusy(false);
    }
  };

  const tone = pending ? "amber" : a.status === "approved" ? "allow" : "block";

  return (
    <div className="hairline border-line bg-panel/60 p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="font-display text-[13px] text-ink">{a.action}</span>
        <Pill tone={tone}>{a.status}</Pill>
      </div>
      <div className="mt-1 text-[12px] text-muted">{a.reason}</div>
      <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-[11px] text-muted-2">
        <span>agent: <span className="text-muted">{a.agent_id}</span></span>
        {a.parameters?.amount != null && (
          <span>
            amount: <span className="text-muted">{String(a.parameters.amount)}</span>
          </span>
        )}
        <span>{relTime(a.created_at)}</span>
        {a.approver && <span>by: <span className="text-muted">{a.approver}</span></span>}
      </div>

      {pending && (
        <div className="mt-3 flex gap-2">
          <button
            disabled={busy}
            onClick={() => resolve("approve")}
            className={cx(
              "flex-1 hairline border-allow/50 bg-allow/10 py-1.5 text-[11px] uppercase tracking-wider text-allow hover:bg-allow/20 disabled:opacity-40",
            )}
          >
            Approve
          </button>
          <button
            disabled={busy}
            onClick={() => resolve("reject")}
            className="flex-1 hairline border-block/50 bg-block/10 py-1.5 text-[11px] uppercase tracking-wider text-block hover:bg-block/20 disabled:opacity-40"
          >
            Reject
          </button>
        </div>
      )}
    </div>
  );
}
