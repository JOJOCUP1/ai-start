# atr-sdk

The Agent Trust Runtime **Python SDK** — a thin interceptor that wraps an
agent's tool calls and checks each one with the engine before it runs.

## Install

```bash
pip install -e ".[dev]"     # from the sdk-python/ directory
```

## Use

```python
from atr_sdk import TrustRuntime, ActionBlocked, ApprovalRequired

trust = TrustRuntime(engine_url="http://localhost:8000", agent_id="billing-agent")

# Declare the run's intent (goal + allowed scope).
trust.start_run(goal="Pay approved invoices", allowed_tools=["money_transfer"])

@trust.guard(tool="money_transfer")
def money_transfer(recipient: str, amount: float, currency: str = "EUR") -> str:
    return f"sent {amount} {currency} to {recipient}"   # the real side effect

try:
    money_transfer("acme", 100)        # allowed
    money_transfer("acme", 5_000)      # over the spend limit
except ApprovalRequired as e:
    print("needs a human:", e.result.reason)
except ActionBlocked as e:
    print("blocked:", e.result.reason)
```

In **shadow mode** (the default) nothing is ever blocked — the call always runs
and the engine just records what it *would* have done. Flip the engine to
`enforce` (or pass `mode="enforce"`) to make `guard` actually stop actions.

## Behaviour

| engine verdict   | shadow mode        | enforce mode              |
|------------------|--------------------|---------------------------|
| `allow`          | runs               | runs                      |
| `needs_approval` | runs (recorded)    | raises `ApprovalRequired` |
| `block`          | runs (recorded)    | raises `ActionBlocked`    |

If the engine is unreachable, `guard` **fails closed** by default (blocks).
