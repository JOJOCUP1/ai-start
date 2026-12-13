import type {
  Approval,
  Health,
  IntentContract,
  PoliciesResponse,
  TraceRecord,
  VerifyResponse,
} from "./types";

const BASE =
  process.env.NEXT_PUBLIC_ENGINE_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(BASE + path, { cache: "no-store" });
  if (!res.ok) throw new Error(`GET ${path} -> ${res.status}`);
  return (await res.json()) as T;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} -> ${res.status}`);
  return (await res.json()) as T;
}

function qs(params: Record<string, string | number | undefined>): string {
  const p = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== "")
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`);
  return p.length ? "?" + p.join("&") : "";
}

export const api = {
  base: BASE,
  health: () => get<Health>("/health"),
  traces: (params: { agent_id?: string; run_id?: string; action?: string; limit?: number } = {}) =>
    get<TraceRecord[]>("/traces" + qs(params)),
  trace: (runId: string) => get<TraceRecord[]>(`/traces/${encodeURIComponent(runId)}`),
  intent: (runId: string) => get<IntentContract>(`/intent/${encodeURIComponent(runId)}`),
  policies: () => get<PoliciesResponse>("/policies"),
  approvals: (status?: string) => get<Approval[]>("/approvals" + qs({ status })),
  verify: () => get<VerifyResponse>("/audit/verify"),
  approve: (body: { approval_id: string; decision: "approve" | "reject"; approver?: string; note?: string }) =>
    post<Approval>("/approve", body),
};
