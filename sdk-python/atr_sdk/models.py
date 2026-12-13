"""Client-side data types (plain dataclasses — no pydantic dependency)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CheckResult:
    """The engine's verdict for an intended action."""

    trace_id: str
    seq: int
    decision: str  # "allow" | "block" | "needs_approval"
    allowed: bool  # whether the SDK should execute (always True in shadow mode)
    mode: str  # "shadow" | "enforce"
    would_block: bool
    reason: str
    matched_policies: list[dict[str, Any]] = field(default_factory=list)
    approval_id: str | None = None
    hash: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def blocked(self) -> bool:
        return self.decision == "block"

    @property
    def needs_approval(self) -> bool:
        return self.decision == "needs_approval"

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "CheckResult":
        return cls(
            trace_id=d.get("trace_id", ""),
            seq=int(d.get("seq", 0)),
            decision=d.get("decision", ""),
            allowed=bool(d.get("allowed", False)),
            mode=d.get("mode", ""),
            would_block=bool(d.get("would_block", False)),
            reason=d.get("reason", ""),
            matched_policies=d.get("matched_policies") or [],
            approval_id=d.get("approval_id"),
            hash=d.get("hash", ""),
            raw=d,
        )
