import type { ReactNode } from "react";
import { cx } from "@/lib/util";

export function Panel({
  title,
  right,
  children,
  className,
  bodyClassName,
}: {
  title?: ReactNode;
  right?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClassName?: string;
}) {
  return (
    <section
      className={cx("hairline border-line bg-panel/70 backdrop-blur-sm", className)}
    >
      {(title || right) && (
        <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-2.5">
          <h2 className="font-display text-[12px] uppercase tracking-[0.18em] text-ink">
            {title}
          </h2>
          {right && <div className="text-[11px] text-muted">{right}</div>}
        </header>
      )}
      <div className={cx("p-4", bodyClassName)}>{children}</div>
    </section>
  );
}

export function Pill({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: "neutral" | "allow" | "block" | "amber" | "teal";
  className?: string;
}) {
  const tones: Record<string, string> = {
    neutral: "text-muted border-line",
    allow: "text-allow border-allow/40 bg-allow/5",
    block: "text-block border-block/40 bg-block/5",
    amber: "text-amber border-amber/40 bg-amber/5",
    teal: "text-teal border-teal/40 bg-teal/5",
  };
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 hairline px-2 py-0.5 text-[11px] uppercase tracking-wider",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="px-4 py-10 text-center text-[12px] text-muted-2">{children}</div>
  );
}

export function Dot({ className }: { className?: string }) {
  return <span className={cx("inline-block h-1.5 w-1.5 rounded-full", className)} />;
}
