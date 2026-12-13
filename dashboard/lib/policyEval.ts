import type { Decision, Policy, TraceRecord } from "./types";
import { num } from "./util";

export interface DryVerdict {
  trace: TraceRecord;
  verdict: Decision;
  reason: string;
  changed: boolean; // verdict differs from what the engine actually recorded
}

export interface DrySummary {
  total: number;
  allow: number;
  block: number;
  needs_approval: number;
  changed: number;
  verdicts: DryVerdict[];
}

const WINDOW_SECONDS: Record<string, number> = {
  per_minute: 60,
  per_hour: 3600,
  per_day: 86400,
};

function bucket(iso: string, secs: number): number {
  return Math.floor(new Date(iso).getTime() / 1000 / secs);
}

function spendKey(p: Policy, t: TraceRecord): string {
  if (p.window === "per_run") return "run:" + (t.run_id ?? t.agent_id);
  const s = WINDOW_SECONDS[p.window] ?? 60;
  return `${t.agent_id}:${p.window}:${bucket(t.ts, s)}`;
}

function rateKey(p: Policy, t: TraceRecord): string {
  if (p.window_seconds) return `${t.agent_id}:cust:${bucket(t.ts, p.window_seconds)}`;
  const s = WINDOW_SECONDS[p.window] ?? 60;
  return `${t.agent_id}:${p.window}:${bucket(t.ts, s)}`;
}

/**
 * Re-run a single policy over historical traces, client-side, with the same
 * semantics the engine uses (enforce-style: spend accumulates only when the
 * action would be allowed). This powers "Test against history" — a dry-run that
 * shows what a policy WOULD have done, without touching the engine.
 */
export function testPolicy(p: Policy, traces: TraceRecord[]): DrySummary {
  const asc = [...traces].sort((a, b) => a.seq - b.seq);
  const spend: Record<string, number> = {};
  const rate: Record<string, number> = {};
  const verdicts: DryVerdict[] = [];

  for (const t of asc) {
    let verdict: Decision = "allow";
    let reason = "no match";

    if (p.type === "deny_list") {
      if (p.tools.includes(t.action)) {
        verdict = "block";
        reason = `'${t.action}' is on deny list '${p.id}'`;
      }
    } else if (p.type === "allow_list") {
      if (!p.tools.includes(t.action)) {
        verdict = "block";
        reason = `'${t.action}' is not in allow list`;
      }
    } else if (p.type === "spend_limit") {
      const applies = p.tool == null || p.tool === t.action;
      const amt = num(t.parameters?.[p.amount_field ?? "amount"]);
      if (applies && amt != null && p.limit != null) {
        const key = spendKey(p, t);
        const projected = (spend[key] ?? 0) + amt;
        if (projected > p.limit) {
          verdict = p.on_exceed === "needs_approval" ? "needs_approval" : "block";
          reason = `spend ${projected} would exceed ${p.limit} (${p.window})`;
        } else {
          spend[key] = projected;
        }
      }
    } else if (p.type === "rate_limit") {
      const key = rateKey(p, t);
      const c = (rate[key] ?? 0) + 1;
      rate[key] = c;
      if (p.max_actions != null && c > p.max_actions) {
        verdict = p.on_exceed === "needs_approval" ? "needs_approval" : "block";
        reason = `rate ${c} exceeds ${p.max_actions} per ${p.window}`;
      }
    }

    verdicts.push({ trace: t, verdict, reason, changed: verdict !== t.decision });
  }

  verdicts.reverse(); // newest first for display
  return {
    total: verdicts.length,
    allow: verdicts.filter((v) => v.verdict === "allow").length,
    block: verdicts.filter((v) => v.verdict === "block").length,
    needs_approval: verdicts.filter((v) => v.verdict === "needs_approval").length,
    changed: verdicts.filter((v) => v.changed).length,
    verdicts,
  };
}
