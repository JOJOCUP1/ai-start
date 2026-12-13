"""Wire models (request/response) and shared enums.

These are the public HTTP contract between the SDK and the engine. The SDK does
not import this module — it speaks the same JSON — so the two stay loosely
coupled, but this is the single source of truth for field names.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Decision(str, Enum):
    """Policy verdict for an action."""

    ALLOW = "allow"
    BLOCK = "block"
    NEEDS_APPROVAL = "needs_approval"


# Ordering used to aggregate multiple policy matches: worst wins.
DECISION_SEVERITY = {Decision.ALLOW: 0, Decision.NEEDS_APPROVAL: 1, Decision.BLOCK: 2}


class Mode(str, Enum):
    SHADOW = "shadow"
    ENFORCE = "enforce"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalDecision(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"


# --------------------------------------------------------------------------- #
# /check
# --------------------------------------------------------------------------- #
class CheckRequest(BaseModel):
    agent_id: str = Field(..., description="Stable id of the calling agent.")
    run_id: str | None = Field(
        None, description="Run this action belongs to (from /intent). Optional."
    )
    action: str = Field(..., description="Tool / function name the agent wants to call.")
    parameters: dict[str, Any] = Field(
        default_factory=dict, description="Arguments the agent intends to pass."
    )
    metadata: dict[str, Any] = Field(default_factory=dict)
    mode: Mode | None = Field(
        None, description="Per-request override of the engine's enforcement mode."
    )


class PolicyMatch(BaseModel):
    policy_id: str
    type: str
    decision: Decision
    severity: Severity
    reason: str


class CheckResponse(BaseModel):
    trace_id: str = Field(..., description="Id of the audit record written for this check.")
    seq: int = Field(..., description="Monotonic position in the audit hash-chain.")
    decision: Decision = Field(..., description="The policy verdict.")
    allowed: bool = Field(
        ...,
        description=(
            "Whether the SDK should execute the action. In shadow mode this is "
            "always true (the engine only records what it *would* do)."
        ),
    )
    mode: Mode
    would_block: bool = Field(
        ..., description="True when the verdict is not 'allow' (informational in shadow)."
    )
    reason: str
    matched_policies: list[PolicyMatch] = Field(default_factory=list)
    approval_id: str | None = None
    hash: str = Field(..., description="SHA-256 hash of this audit record.")


# --------------------------------------------------------------------------- #
# /intent  (Intent Contract)
# --------------------------------------------------------------------------- #
class IntentRequest(BaseModel):
    agent_id: str
    run_id: str | None = None
    goal: str = Field(..., description="What this run is allowed to accomplish.")
    allowed_tools: list[str] = Field(
        default_factory=list,
        description="Tools the agent is scoped to. Empty = no scope restriction.",
    )
    constraints: dict[str, Any] = Field(default_factory=dict)


class IntentResponse(BaseModel):
    run_id: str
    agent_id: str
    goal: str
    allowed_tools: list[str]
    constraints: dict[str, Any]
    created_at: str
    status: str


# --------------------------------------------------------------------------- #
# /approve
# --------------------------------------------------------------------------- #
class ApproveRequest(BaseModel):
    approval_id: str
    decision: ApprovalDecision
    approver: str | None = None
    note: str | None = None


class ApprovalRecord(BaseModel):
    approval_id: str
    run_id: str | None
    agent_id: str
    action: str
    parameters: dict[str, Any]
    reason: str
    status: str
    approver: str | None = None
    note: str | None = None
    created_at: str
    resolved_at: str | None = None


# --------------------------------------------------------------------------- #
# /traces
# --------------------------------------------------------------------------- #
class TraceRecord(BaseModel):
    trace_id: str
    seq: int
    ts: str
    agent_id: str
    run_id: str | None
    action: str
    parameters: dict[str, Any]
    decision: Decision
    allowed: bool
    mode: Mode
    would_block: bool
    reason: str
    matched_policies: list[PolicyMatch]
    severity: Severity
    prev_hash: str
    hash: str


class VerifyResponse(BaseModel):
    ok: bool
    count: int
    broken_at_seq: int | None = None
    detail: str
