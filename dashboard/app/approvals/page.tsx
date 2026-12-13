"use client";

import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { ApprovalCard } from "@/components/ApprovalCard";
import { Empty, Panel } from "@/components/ui";
import { cx } from "@/lib/util";

const TABS = ["pending", "approved", "rejected", "all"] as const;

export default function ApprovalsPage() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("pending");
  const { data, refresh } = usePoll(
    () => api.approvals(tab === "all" ? undefined : tab),
    3000,
  );

  const items = useMemo(() => data ?? [], [data]);

  return (
    <div className="space-y-4">
      <Panel
        title="Approvals Inbox"
        right={
          <div className="flex">
            {TABS.map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={cx(
                  "hairline -ml-px px-2.5 py-1 text-[11px] uppercase tracking-wider first:ml-0",
                  tab === t
                    ? "border-teal/50 bg-teal/10 text-teal"
                    : "border-line text-muted hover:text-ink",
                )}
              >
                {t}
              </button>
            ))}
          </div>
        }
        bodyClassName="grid gap-3 md:grid-cols-2 lg:grid-cols-3"
      >
        {items.length === 0 ? (
          <div className="md:col-span-2 lg:col-span-3">
            <Empty>
              {tab === "pending"
                ? "No actions are waiting. High-stakes actions in enforce mode land here."
                : `No ${tab} approvals.`}
            </Empty>
          </div>
        ) : (
          items.map((a) => (
            <ApprovalCard key={a.approval_id} approval={a} onResolved={refresh} />
          ))
        )}
      </Panel>

      <p className="text-center text-[11px] text-muted-2">
        Approve / reject works today; the full pause → notify → resume flow
        (Slack/webhook) arrives in M3.
      </p>
    </div>
  );
}
