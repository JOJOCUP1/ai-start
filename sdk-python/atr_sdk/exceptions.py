"""SDK exceptions."""

from __future__ import annotations

from .models import CheckResult


class TrustRuntimeError(Exception):
    """Base class for all SDK errors."""


class ActionBlocked(TrustRuntimeError):
    """Raised (in enforce mode) when a guarded action is blocked by policy."""

    def __init__(self, result: CheckResult) -> None:
        self.result = result
        super().__init__(f"action blocked by policy: {result.reason}")


class ApprovalRequired(TrustRuntimeError):
    """Raised (in enforce mode) when a guarded action needs human approval."""

    def __init__(self, result: CheckResult) -> None:
        self.result = result
        self.approval_id = result.approval_id
        super().__init__(
            f"action requires approval (approval_id={result.approval_id}): {result.reason}"
        )
