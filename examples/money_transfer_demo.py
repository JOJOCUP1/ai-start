"""Runnable demo: a fake "money transfer" agent under the Agent Trust Runtime.

It runs the engine **in-process** (no Docker, no running server, no network) via
FastAPI's TestClient, then drives it through the SDK exactly as a real agent
would. It demonstrates, end to end:

  * an action ALLOWED vs BLOCKED by a spend-limit policy,
  * shadow mode (records what it *would* block) vs enforce mode (actually blocks),
  * the Intent Contract blocking an out-of-scope action,
  * the @guard decorator intercepting real calls,
  * the tamper-evident, hash-chained audit log catching an edited record.

Run it with the project venv:

    python examples/money_transfer_demo.py
"""

from __future__ import annotations

from sqlalchemy import select

from atr_engine.app import create_app
from atr_engine.config import Settings
from atr_engine.db import AuditLog
from atr_sdk import ActionBlocked, ApprovalRequired, TrustRuntime

from fastapi.testclient import TestClient

AGENT = "billing-agent"
GOAL = "Pay approved supplier invoices"
SCOPE = ["money_transfer", "lookup_invoice"]


def hr(title: str) -> None:
    print("\n" + "=" * 74)
    print(title)
    print("=" * 74)


def verdict_line(label: str, r) -> None:
    flag = "OK " if r.allowed else "STOP"
    print(
        f"  [{flag}] {label:<34} -> decision={r.decision:<14} "
        f"allowed={str(r.allowed):<5} would_block={str(r.would_block):<5}"
    )
    print(f"         reason: {r.reason}")


def scenario_verdicts(client: TestClient, mode: str) -> None:
    hr(f"VERDICTS in '{mode}' mode  (engine decides; nothing executed yet)")
    trust = TrustRuntime(client=client, agent_id=AGENT, mode=mode)
    run = trust.start_run(goal=GOAL, allowed_tools=SCOPE)

    verdict_line(
        "transfer EUR 100 (within limit)",
        run.check("money_transfer", {"recipient": "acme", "amount": 100, "currency": "EUR"}),
    )
    verdict_line(
        "transfer EUR 5000 (over EUR 1000 limit)",
        run.check("money_transfer", {"recipient": "acme", "amount": 5000, "currency": "EUR"}),
    )
    verdict_line(
        "delete_account (outside declared intent scope)",
        run.check("delete_account", {"id": 42}),
    )


def scenario_guard_enforced(client: TestClient) -> None:
    hr("THE @guard DECORATOR in 'enforce' mode  (real interception)")
    trust = TrustRuntime(client=client, agent_id=AGENT, mode="enforce")
    trust.start_run(goal=GOAL, allowed_tools=SCOPE)

    @trust.guard(tool="money_transfer")
    def money_transfer(recipient: str, amount: float, currency: str = "EUR") -> str:
        # The real side effect — only runs if the engine allows it.
        return f"moved {amount} {currency} to {recipient}"

    @trust.guard(tool="delete_account")
    def delete_account(account_id: int) -> str:
        return f"deleted account {account_id}"

    print("  calling money_transfer(acme, 100) ...")
    print("    ->", money_transfer("acme", 100))

    print("  calling money_transfer(acme, 5000) ...")
    try:
        money_transfer("acme", 5000)
    except ApprovalRequired as e:
        print(f"    -> NEEDS APPROVAL (id={e.approval_id}): {e.result.reason}")

    print("  calling delete_account(42) ...")
    try:
        delete_account(42)
    except ActionBlocked as e:
        print(f"    -> BLOCKED: {e.result.reason}")


def scenario_tamper_evident(app, client: TestClient) -> None:
    hr("TAMPER-EVIDENT AUDIT  (hash-chain integrity)")
    before = client.get("/audit/verify").json()
    print(f"  verify (untouched): ok={before['ok']}  {before['detail']}")

    # Secretly edit a historical record straight in the database.
    db = app.state.db
    with db.session() as s:
        row = s.execute(select(AuditLog).order_by(AuditLog.seq.asc()).limit(1)).scalar_one()
        print(f"  ...tampering with audit record seq={row.seq}: changing its reason")
        row.reason = "(silently edited after the fact)"
        s.commit()

    after = client.get("/audit/verify").json()
    print(f"  verify (after edit): ok={after['ok']}  {after['detail']}")
    assert before["ok"] and not after["ok"], "hash-chain should detect the edit"
    print("  -> the chain caught the edit. This is what a regulator can rely on.")


def main() -> None:
    # In-memory engine: shadow by default, the bundled policy set.
    settings = Settings(mode="shadow", database_url="sqlite://")
    app = create_app(settings)
    client = TestClient(app)

    print("Agent Trust Runtime — money transfer demo")
    print("policy: EUR 1000 spend limit (per run) -> needs_approval; "
          "allow-list + intent scope -> block")

    scenario_verdicts(client, mode="shadow")
    scenario_verdicts(client, mode="enforce")
    scenario_guard_enforced(client)
    scenario_tamper_evident(app, client)

    hr("AUDIT SUMMARY")
    traces = client.get("/traces", params={"limit": 100}).json()
    print(f"  {len(traces)} actions recorded in the audit log.")
    for t in traces[:6]:
        print(
            f"   seq={t['seq']:<2} {t['mode']:<7} {t['action']:<16} "
            f"decision={t['decision']:<14} allowed={t['allowed']}"
        )


if __name__ == "__main__":
    main()
