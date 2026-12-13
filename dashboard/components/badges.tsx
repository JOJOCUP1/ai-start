import { cx, DECISION_LABEL } from "@/lib/util";
import type { Decision } from "@/lib/types";

const COLORS: Record<Decision, { text: string; border: string; bg: string; dot: string }> = {
  allow: { text: "text-allow", border: "border-allow/40", bg: "bg-allow/5", dot: "bg-allow" },
  block: { text: "text-block", border: "border-block/50", bg: "bg-block/10", dot: "bg-block" },
  needs_approval: {
    text: "text-amber",
    border: "border-amber/40",
    bg: "bg-amber/5",
    dot: "bg-amber",
  },
};

export function DecisionBadge({ decision }: { decision: Decision }) {
  const c = COLORS[decision];
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 hairline px-1.5 py-0.5 text-[10px] font-medium tracking-[0.12em]",
        c.text,
        c.border,
        c.bg,
      )}
    >
      <span className={cx("h-1 w-1 rounded-full", c.dot)} />
      {DECISION_LABEL[decision] ?? decision.toUpperCase()}
    </span>
  );
}

export function StatusLed({
  decision,
  live = false,
}: {
  decision: Decision;
  live?: boolean;
}) {
  const c = COLORS[decision];
  return (
    <span className="relative inline-flex h-2 w-2 items-center justify-center">
      <span className={cx("h-2 w-2 rounded-full", c.dot, live && "animate-blink")} />
      {live && (
        <span
          className={cx("absolute h-2 w-2 rounded-full opacity-40", c.dot)}
          style={{ filter: "blur(3px)" }}
        />
      )}
    </span>
  );
}
