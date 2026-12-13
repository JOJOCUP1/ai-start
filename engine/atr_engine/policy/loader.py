"""Load and validate policy files (YAML).

A policy file looks like::

    version: 1
    mode: shadow          # default enforcement mode for this deployment
    policies:
      - id: transfer-spend-limit
        type: spend_limit
        tool: money_transfer
        amount_field: amount
        limit: 1000
        window: per_run
        on_exceed: needs_approval
        severity: high

Unknown keys are tolerated and preserved on ``Policy.raw`` so the dashboard can
round-trip them.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger("atr.policy")

VALID_TYPES = {"allow_list", "deny_list", "spend_limit", "rate_limit"}
VALID_ON_EXCEED = {"block", "needs_approval"}


@dataclass
class Policy:
    id: str
    type: str
    description: str = ""
    severity: str = "medium"
    enabled: bool = True

    # allow_list / deny_list
    tools: list[str] = field(default_factory=list)

    # spend_limit
    tool: str | None = None  # None => applies to every tool
    amount_field: str = "amount"
    currency_field: str | None = "currency"
    limit: float | None = None
    window: str = "per_run"

    # rate_limit
    max_actions: int | None = None
    window_seconds: int | None = None

    # spend_limit / rate_limit
    on_exceed: str = "block"

    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class PolicySet:
    mode: str
    policies: list[Policy] = field(default_factory=list)
    source: str = "<defaults>"

    def by_type(self, type_: str) -> list[Policy]:
        return [p for p in self.policies if p.enabled and p.type == type_]


def _coerce_policy(raw: dict[str, Any]) -> Policy:
    pid = raw.get("id")
    ptype = raw.get("type")
    if not pid:
        raise ValueError("policy is missing required field 'id'")
    if ptype not in VALID_TYPES:
        raise ValueError(f"policy {pid!r}: invalid type {ptype!r}; expected {VALID_TYPES}")
    on_exceed = raw.get("on_exceed", "block")
    if on_exceed not in VALID_ON_EXCEED:
        raise ValueError(
            f"policy {pid!r}: invalid on_exceed {on_exceed!r}; expected {VALID_ON_EXCEED}"
        )
    return Policy(
        id=pid,
        type=ptype,
        description=raw.get("description", ""),
        severity=raw.get("severity", "medium"),
        enabled=raw.get("enabled", True),
        tools=list(raw.get("tools", []) or []),
        tool=raw.get("tool"),
        amount_field=raw.get("amount_field", "amount"),
        currency_field=raw.get("currency_field", "currency"),
        limit=raw.get("limit"),
        window=raw.get("window", "per_run"),
        max_actions=raw.get("max_actions"),
        window_seconds=raw.get("window_seconds"),
        on_exceed=on_exceed,
        raw=raw,
    )


def parse_policies(doc: dict[str, Any], source: str = "<inline>") -> PolicySet:
    """Build a PolicySet from an already-parsed mapping."""
    mode = (doc.get("mode") or "shadow").strip().lower()
    policies = [_coerce_policy(p) for p in (doc.get("policies") or [])]
    return PolicySet(mode=mode, policies=policies, source=source)


def _builtin_default() -> PolicySet:
    """Minimal safe defaults used when no policy file is present."""
    return PolicySet(
        mode="shadow",
        policies=[
            Policy(
                id="builtin-rate-limit",
                type="rate_limit",
                description="Fallback: 60 actions / minute / agent.",
                severity="medium",
                max_actions=60,
                window="per_minute",
                on_exceed="block",
            )
        ],
        source="<builtin-default>",
    )


def load_policies(path: str | Path | None) -> PolicySet:
    """Load a policy file. Falls back to builtin defaults if it is missing."""
    if path is None:
        return _builtin_default()
    p = Path(path)
    if not p.exists():
        log.warning("policy file %s not found; using builtin defaults", p)
        return _builtin_default()
    with p.open("r", encoding="utf-8") as fh:
        doc = yaml.safe_load(fh) or {}
    return parse_policies(doc, source=str(p))
