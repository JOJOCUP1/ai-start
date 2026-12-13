// The HTTP contract exposed by the engine (engine/atr_engine/models.py).

export type Decision = "allow" | "block" | "needs_approval";
export type Mode = "shadow" | "enforce";
export type Severity = "low" | "medium" | "high" | "critical";

export interface PolicyMatch {
  policy_id: string;
  type: string;
  decision: Decision;
  severity: Severity;
  reason: string;
}

export interface TraceRecord {
  trace_id: string;
  seq: number;
  ts: string;
  agent_id: string;
  run_id: string | null;
  action: string;
  parameters: Record<string, unknown>;
  decision: Decision;
  allowed: boolean;
  mode: Mode;
  would_block: boolean;
  reason: string;
  matched_policies: PolicyMatch[];
  severity: Severity;
  prev_hash: string;
  hash: string;
}

export interface IntentContract {
  run_id: string;
  agent_id: string;
  goal: string;
  allowed_tools: string[];
  constraints: Record<string, unknown>;
  created_at: string;
  status: string;
}

export interface Approval {
  approval_id: string;
  run_id: string | null;
  agent_id: string;
  action: string;
  parameters: Record<string, unknown>;
  reason: string;
  status: "pending" | "approved" | "rejected";
  approver: string | null;
  note: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface Policy {
  id: string;
  type: "allow_list" | "deny_list" | "spend_limit" | "rate_limit";
  description: string;
  severity: Severity;
  enabled: boolean;
  tools: string[];
  tool: string | null;
  amount_field: string;
  currency_field: string | null;
  limit: number | null;
  window: string;
  max_actions: number | null;
  window_seconds: number | null;
  on_exceed: "block" | "needs_approval";
}

export interface PoliciesResponse {
  mode: Mode;
  source: string;
  policies: Policy[];
}

export interface VerifyResponse {
  ok: boolean;
  count: number;
  broken_at_seq: number | null;
  detail: string;
}

export interface Health {
  status: string;
  service: string;
  version: string;
  mode: Mode;
  policies: number;
  policy_source: string;
}
