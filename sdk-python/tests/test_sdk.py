"""SDK tests: the @guard decorator against an in-process engine."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from atr_engine.app import create_app
from atr_engine.config import DEFAULT_POLICY_FILE, Settings
from atr_sdk import ActionBlocked, ApprovalRequired, TrustRuntime


def make_runtime(mode: str) -> tuple[TrustRuntime, TestClient]:
    app = create_app(
        Settings(mode=mode, database_url="sqlite://", policy_file=DEFAULT_POLICY_FILE)
    )
    tc = TestClient(app)
    return TrustRuntime(client=tc, agent_id="t", mode=mode), tc


def test_guard_allows_within_limit():
    rt, _ = make_runtime("enforce")
    rt.start_run("g", allowed_tools=["money_transfer"])

    @rt.guard(tool="money_transfer")
    def money_transfer(recipient, amount, currency="EUR"):
        return "sent"

    assert money_transfer("acme", 100) == "sent"


def test_guard_raises_approval_over_limit():
    rt, _ = make_runtime("enforce")
    rt.start_run("g", allowed_tools=["money_transfer"])

    @rt.guard(tool="money_transfer")
    def money_transfer(recipient, amount, currency="EUR"):
        return "sent"

    with pytest.raises(ApprovalRequired):
        money_transfer("acme", 5000)


def test_guard_blocks_out_of_scope():
    rt, _ = make_runtime("enforce")
    rt.start_run("g", allowed_tools=["money_transfer"])

    @rt.guard()
    def delete_account(account_id):
        return "deleted"

    with pytest.raises(ActionBlocked):
        delete_account(1)


def test_shadow_executes_even_when_it_would_block():
    rt, _ = make_runtime("shadow")
    rt.start_run("g", allowed_tools=["money_transfer"])

    @rt.guard(tool="money_transfer")
    def money_transfer(recipient, amount, currency="EUR"):
        return "sent"

    # Over the limit, but shadow mode runs it anyway (and records the verdict).
    assert money_transfer("acme", 5000) == "sent"


def test_params_are_bound_and_recorded():
    rt, tc = make_runtime("shadow")
    rt.start_run("g", allowed_tools=["money_transfer"])

    @rt.guard(tool="money_transfer")
    def money_transfer(recipient, amount, currency="EUR"):
        return "sent"

    money_transfer("acme", 1234)
    traces = tc.get("/traces").json()
    assert traces[0]["parameters"]["amount"] == 1234
    assert traces[0]["parameters"]["recipient"] == "acme"


def test_fail_closed_when_engine_unreachable():
    # No client wired and a bogus URL -> connection error -> fail closed.
    rt = TrustRuntime(engine_url="http://127.0.0.1:9", agent_id="t", mode="enforce")

    @rt.guard(tool="money_transfer")
    def money_transfer(recipient, amount, currency="EUR"):
        return "sent"

    with pytest.raises(ActionBlocked):
        money_transfer("acme", 100)
    rt.close()
