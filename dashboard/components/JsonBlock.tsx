"use client";

import { useState } from "react";
import { cx } from "@/lib/util";

export function JsonBlock({
  data,
  label = "parameters",
  defaultOpen = false,
}: {
  data: unknown;
  label?: string;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const json = JSON.stringify(data ?? {}, null, 2);
  const empty = json === "{}" || json === "null";

  return (
    <div className="hairline border-line bg-bg-2">
      <button
        onClick={() => setOpen((v) => !v)}
        disabled={empty}
        className="flex w-full items-center justify-between px-2.5 py-1 text-[11px] text-muted hover:text-ink disabled:opacity-50"
      >
        <span className="uppercase tracking-wider">
          {label} {empty && <span className="text-muted-2">· empty</span>}
        </span>
        {!empty && <span className="text-muted-2">{open ? "▾" : "▸"}</span>}
      </button>
      {open && !empty && (
        <pre className={cx("overflow-x-auto border-t border-line px-3 py-2 text-[12px] text-teal/90")}>
          {json}
        </pre>
      )}
    </div>
  );
}
