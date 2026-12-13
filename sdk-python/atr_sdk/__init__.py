"""Agent Trust Runtime — Python SDK.

Wrap an agent's tool/function calls so each intended action is checked by the
engine *before* it runs:

    from atr_sdk import TrustRuntime

    trust = TrustRuntime(engine_url="http://localhost:8000", agent_id="billing-agent")
    trust.start_run(goal="Pay approved invoices", allowed_tools=["money_transfer"])

    @trust.guard(tool="money_transfer")
    def money_transfer(recipient: str, amount: float, currency: str = "EUR") -> str:
        ...  # actually move money — only runs if the engine allows it
"""

from .client import Run, TrustRuntime
from .exceptions import ActionBlocked, ApprovalRequired, TrustRuntimeError
from .models import CheckResult

__all__ = [
    "TrustRuntime",
    "Run",
    "CheckResult",
    "ActionBlocked",
    "ApprovalRequired",
    "TrustRuntimeError",
]
__version__ = "0.1.0"
