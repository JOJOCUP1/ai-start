"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { api } from "@/lib/api";
import { usePoll } from "@/lib/usePoll";
import { cx } from "@/lib/util";

const NAV = [
  { href: "/", label: "Live Activity" },
  { href: "/policies", label: "Policies" },
  { href: "/audit", label: "Audit" },
  { href: "/approvals", label: "Approvals" },
];

export function Header() {
  const pathname = usePathname();
  const { data: health, error } = usePoll(() => api.health(), 5000);
  const connected = !error && !!health;
  const mode = health?.mode;

  return (
    <header className="glow-top sticky top-0 z-20 border-b border-line bg-bg/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1320px] items-center gap-6 px-5 py-3">
        <Link href="/" className="flex items-center gap-3">
          <div className="relative grid h-8 w-8 place-items-center border border-teal/50 bg-teal/10">
            <span className="font-display text-[15px] font-bold text-teal">A</span>
            <span className="absolute -right-0.5 -top-0.5 h-1.5 w-1.5 rounded-full bg-teal animate-blink" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-[13px] uppercase tracking-[0.2em] text-ink">
              Agent Trust Runtime
            </div>
            <div className="text-[10px] uppercase tracking-[0.25em] text-muted-2">
              Control Plane
            </div>
          </div>
        </Link>

        <nav className="ml-2 flex items-center gap-1">
          {NAV.map((n) => {
            const active = n.href === "/" ? pathname === "/" : pathname.startsWith(n.href);
            return (
              <Link
                key={n.href}
                href={n.href}
                className={cx(
                  "hairline border-transparent px-3 py-1.5 text-[11px] uppercase tracking-wider transition-colors",
                  active
                    ? "border-line bg-panel-2 text-ink"
                    : "text-muted hover:text-ink",
                )}
              >
                {n.label}
              </Link>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          {mode && (
            <span
              className={cx(
                "hairline px-2.5 py-1 text-[11px] uppercase tracking-widest",
                mode === "enforce"
                  ? "border-teal/50 bg-teal/10 text-teal"
                  : "border-line text-muted",
              )}
            >
              {mode === "enforce" ? "● enforce" : "○ shadow"}
            </span>
          )}
          <span
            className={cx(
              "hairline flex items-center gap-1.5 px-2.5 py-1 text-[11px] uppercase tracking-widest",
              connected ? "border-allow/40 text-allow" : "border-block/50 text-block",
            )}
          >
            <span
              className={cx(
                "h-1.5 w-1.5 rounded-full",
                connected ? "bg-allow animate-blink" : "bg-block",
              )}
            />
            {connected ? "live" : "offline"}
          </span>
          <a
            href={`${api.base}/docs`}
            target="_blank"
            rel="noreferrer"
            className="hairline border-line px-2.5 py-1 text-[11px] uppercase tracking-widest text-muted hover:text-ink"
          >
            API
          </a>
        </div>
      </div>
    </header>
  );
}
