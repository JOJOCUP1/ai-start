import type { Policy } from "./types";

function scalar(v: unknown): string {
  if (typeof v === "number" || typeof v === "boolean") return String(v);
  const s = String(v);
  // Quote when YAML could misread it.
  if (s === "" || /[:#\-{}\[\],&*?|<>=!%@`"']/.test(s) || /^\s|\s$/.test(s)) {
    return JSON.stringify(s);
  }
  return s;
}

/** Emit a single policy as YAML (the fields the engine understands). */
export function policyToYaml(p: Policy): string {
  const lines: string[] = [];
  const add = (k: string, v: unknown) => {
    if (v === undefined || v === null || v === "") return;
    if (Array.isArray(v) && v.length === 0) return;
    lines.push(`${k}: ${scalar(v)}`);
  };

  add("id", p.id);
  add("type", p.type);
  if (p.description) add("description", p.description);
  if (p.tools && p.tools.length) {
    lines.push("tools:");
    for (const t of p.tools) lines.push(`  - ${scalar(t)}`);
  }
  add("tool", p.tool ?? undefined);
  if (p.type === "spend_limit") {
    add("amount_field", p.amount_field);
    add("currency_field", p.currency_field ?? undefined);
    add("limit", p.limit ?? undefined);
  }
  if (p.type === "spend_limit" || p.type === "rate_limit") {
    add("window", p.window);
    add("on_exceed", p.on_exceed);
  }
  if (p.type === "rate_limit") {
    add("max_actions", p.max_actions ?? undefined);
    add("window_seconds", p.window_seconds ?? undefined);
  }
  add("severity", p.severity);
  return lines.join("\n");
}

export function policySetToYaml(mode: string, policies: Policy[]): string {
  const head = `version: 1\nmode: ${mode}\npolicies:`;
  const body = policies
    .map((p) =>
      policyToYaml(p)
        .split("\n")
        .map((l, i) => (i === 0 ? `  - ${l}` : `    ${l}`))
        .join("\n"),
    )
    .join("\n");
  return `${head}\n${body}\n`;
}
