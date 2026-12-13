"""Unit tests for the deterministic policy engine (no HTTP, no DB)."""

from __future__ import annotations

from types import SimpleNamespace

from atr_engine.counters import InMemoryCounters
from atr_engine.models import CheckRequest, Decision
from atr_engine.policy.engine import PolicyEngine
from atr_engine.policy.loader import Policy, PolicySet


def make_engine(*policies: Policy) -> PolicyEngine:
    return PolicyEngine(PolicySet(mode="enforce", policies=list(policies)), InMemoryCounters())


def req(action: str, params: dict | None = None, run_id: str = "r1") -> CheckRequest:
    return CheckRequest(agent_id="a1", run_id=run_id, action=action, parameters=params or {})


def test_deny_list_blocks():
    eng = make_engine(
        Policy(id="dl", type="deny_list", tools=["drop_database"], severity="critical")
    )
    assert eng.evaluate(req("drop_database")).decision is Decision.BLOCK
    assert eng.evaluate(req("read_file")).decision is Decision.ALLOW


def test_allow_list_blocks_unlisted():
    eng = make_engine(Policy(id="al", type="allow_list", tools=["money_transfer"]))
    assert eng.evaluate(req("money_transfer")).decision is Decision.ALLOW
    assert eng.evaluate(req("delete_account")).decision is Decision.BLOCK


def test_spend_limit_allows_under_and_flags_over():
    pol = Policy(
        id="sl",
        type="spend_limit",
        tool="money_transfer",
        amount_field="amount",
        limit=1000,
        window="per_run",
        on_exceed="needs_approval",
        severity="high",
    )
    eng = make_engine(pol)
    assert eng.evaluate(req("money_transfer", {"amount": 500})).decision is Decision.ALLOW
    assert (
        eng.evaluate(req("money_transfer", {"amount": 5000})).decision
        is Decision.NEEDS_APPROVAL
    )


def test_spend_limit_is_cumulative_per_run():
    pol = Policy(
        id="sl",
        type="spend_limit",
        tool="money_transfer",
        limit=1000,
        window="per_run",
        on_exceed="needs_approval",
    )
    eng = make_engine(pol)
    first = req("money_transfer", {"amount": 600})
    assert eng.evaluate(first).decision is Decision.ALLOW
    eng.record_spend(first, allowed=True)  # 600 spent

    second = req("money_transfer", {"amount": 600})  # 600 + 600 = 1200 > 1000
    assert eng.evaluate(second).decision is Decision.NEEDS_APPROVAL


def test_blocked_spend_is_not_accumulated():
    pol = Policy(id="sl", type="spend_limit", tool="money_transfer", limit=1000)
    eng = make_engine(pol)
    over = req("money_transfer", {"amount": 5000})
    assert eng.evaluate(over).decision is Decision.BLOCK
    eng.record_spend(over, allowed=False)  # blocked -> not counted
    # A subsequent small transfer is unaffected.
    assert eng.evaluate(req("money_transfer", {"amount": 100})).decision is Decision.ALLOW


def test_rate_limit_blocks_after_threshold():
    pol = Policy(
        id="rl", type="rate_limit", max_actions=2, window="per_minute", on_exceed="block"
    )
    eng = make_engine(pol)
    assert eng.evaluate(req("x")).decision is Decision.ALLOW  # 1
    assert eng.evaluate(req("x")).decision is Decision.ALLOW  # 2
    assert eng.evaluate(req("x")).decision is Decision.BLOCK  # 3 > 2


def test_intent_scope_blocks_out_of_scope_action():
    eng = make_engine()
    intent = SimpleNamespace(allowed_tools=["money_transfer"])
    assert eng.evaluate(req("money_transfer"), intent).decision is Decision.ALLOW
    out = eng.evaluate(req("delete_account"), intent)
    assert out.decision is Decision.BLOCK
    assert "intent scope" in out.reason


def test_worst_decision_wins():
    eng = make_engine(
        Policy(id="dl", type="deny_list", tools=["money_transfer"], severity="critical"),
        Policy(id="sl", type="spend_limit", tool="money_transfer", limit=10,
               on_exceed="needs_approval"),
    )
    # deny (block) must win over spend (needs_approval).
    res = eng.evaluate(req("money_transfer", {"amount": 9999}))
    assert res.decision is Decision.BLOCK
    assert len(res.matches) == 2
