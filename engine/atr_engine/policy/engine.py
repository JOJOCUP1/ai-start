"""Deterministic policy evaluation — the fast first tier.

Evaluation order (worst verdict wins):
  1. Intent scope     — action must be inside the run's declared Intent Contract.
  2. Deny list        — explicitly forbidden tools.
  3. Allow list       — if present, only listed tools may run.
  4. Spend limit      — cumulative amount per window vs a cap.
  5. Rate limit       — action count per window vs a cap.

Side effects are deliberately minimal:
  * ``evaluate`` increments the *rate* counter (rate limiting is attempt-based, so
    every check must count), and only *reads* spend.
  * ``record_spend`` is called by the caller after it knows whether the action
    will actually execute, so blocked spend is never accumulated (in shadow mode
    the action does run, so it is).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ..counters import Counters, window_key
from ..models import DECISION_SEVERITY, Decision, Severity
from .loader import Policy, PolicySet


@dataclass
class EvalResult:
    decision: Decision
    reason: str
    matches: list[dict[str, Any]] = field(default_factory=list)


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _severity(value: str) -> Severity:
    try:
        return Severity(value)
    except ValueError:
        return Severity.MEDIUM


def _match(policy_id: str, type_: str, decision: Decision, severity: Severity, reason: str) -> dict[str, Any]:
    return {
        "policy_id": policy_id,
        "type": type_,
        "decision": decision.value,
        "severity": severity.value,
        "reason": reason,
    }


class PolicyEngine:
    def __init__(self, policy_set: PolicySet, counters: Counters) -> None:
        self.policy_set = policy_set
        self.counters = counters

    # -- key derivation (shared by evaluate + record_spend) ----------------- #
    def _spend_key(self, policy: Policy, req: Any) -> tuple[str, int | None]:
        scope = (req.run_id if policy.window == "per_run" else req.agent_id) or req.agent_id
        return window_key(f"spend:{policy.id}:{scope}", policy.window)

    def _rate_key(self, policy: Policy, req: Any) -> tuple[str, int | None]:
        base = f"rate:{policy.id}:{req.agent_id}"
        if policy.window_seconds:
            bucket = int(time.time() // policy.window_seconds)
            return f"{base}:custom:{bucket}", policy.window_seconds * 2
        return window_key(base, policy.window)

    # -- main entrypoint ---------------------------------------------------- #
    def evaluate(self, req: Any, intent: Any | None = None) -> EvalResult:
        matches: list[dict[str, Any]] = []

        # 1. Intent scope (Feature 1, deterministic part).
        if intent is not None and intent.allowed_tools and req.action not in intent.allowed_tools:
            matches.append(
                _match(
                    "intent-scope",
                    "intent_scope",
                    Decision.BLOCK,
                    Severity.HIGH,
                    f"action '{req.action}' is outside the run's declared intent scope "
                    f"{sorted(intent.allowed_tools)} (possible drift or injection)",
                )
            )

        # 2. Deny list.
        for policy in self.policy_set.by_type("deny_list"):
            if req.action in policy.tools:
                matches.append(
                    _match(
                        policy.id,
                        "deny_list",
                        Decision.BLOCK,
                        _severity(policy.severity),
                        f"action '{req.action}' is on deny list '{policy.id}'",
                    )
                )

        # 3. Allow list (union across all allow_list policies).
        allow_policies = self.policy_set.by_type("allow_list")
        if allow_policies:
            allowed_union: set[str] = set()
            for policy in allow_policies:
                allowed_union.update(policy.tools)
            if req.action not in allowed_union:
                owner = allow_policies[0]
                matches.append(
                    _match(
                        owner.id,
                        "allow_list",
                        Decision.BLOCK,
                        _severity(owner.severity),
                        f"action '{req.action}' is not in allow list "
                        f"{sorted(allowed_union)}",
                    )
                )

        # 4. Spend limit (read-only here).
        for policy in self.policy_set.by_type("spend_limit"):
            if policy.limit is None:
                continue
            if policy.tool is not None and policy.tool != req.action:
                continue
            amount = _as_float(req.parameters.get(policy.amount_field))
            if amount is None:
                continue
            key, _ = self._spend_key(policy, req)
            projected = self.counters.get(key) + amount
            if projected > policy.limit:
                currency = ""
                if policy.currency_field:
                    cur = req.parameters.get(policy.currency_field)
                    currency = f" {cur}" if cur else ""
                decision = (
                    Decision.NEEDS_APPROVAL
                    if policy.on_exceed == "needs_approval"
                    else Decision.BLOCK
                )
                matches.append(
                    _match(
                        policy.id,
                        "spend_limit",
                        decision,
                        _severity(policy.severity),
                        f"spend {projected:g}{currency} would exceed limit "
                        f"{policy.limit:g}{currency} ({policy.window}) for '{policy.id}'",
                    )
                )

        # 5. Rate limit (attempt-based: counts this attempt).
        for policy in self.policy_set.by_type("rate_limit"):
            if policy.max_actions is None:
                continue
            key, ttl = self._rate_key(policy, req)
            count = self.counters.incr(key, 1, ttl)
            if count > policy.max_actions:
                decision = (
                    Decision.NEEDS_APPROVAL
                    if policy.on_exceed == "needs_approval"
                    else Decision.BLOCK
                )
                matches.append(
                    _match(
                        policy.id,
                        "rate_limit",
                        decision,
                        _severity(policy.severity),
                        f"rate {int(count)} exceeds {policy.max_actions} per "
                        f"{policy.window} for '{policy.id}'",
                    )
                )

        return self._aggregate(matches)

    def _aggregate(self, matches: list[dict[str, Any]]) -> EvalResult:
        if not matches:
            return EvalResult(decision=Decision.ALLOW, reason="no policy violated", matches=[])
        worst = max(matches, key=lambda m: DECISION_SEVERITY[Decision(m["decision"])])
        return EvalResult(
            decision=Decision(worst["decision"]),
            reason=worst["reason"],
            matches=matches,
        )

    def record_spend(self, req: Any, allowed: bool) -> None:
        """Accumulate executed spend. No-op when the action will not run."""
        if not allowed:
            return
        for policy in self.policy_set.by_type("spend_limit"):
            if policy.limit is None:
                continue
            if policy.tool is not None and policy.tool != req.action:
                continue
            amount = _as_float(req.parameters.get(policy.amount_field))
            if not amount:
                continue
            key, ttl = self._spend_key(policy, req)
            self.counters.incr(key, amount, ttl)
