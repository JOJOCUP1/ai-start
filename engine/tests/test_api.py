"""End-to-end API tests via FastAPI TestClient."""

from __future__ import annotations


def test_root_index(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["docs"] == "/docs"
    assert body["service"]
    assert any("POST /check" in e for e in body["endpoints"])


def test_dashboard_served(client):
    r = client.get("/dashboard")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Agent Trust Runtime" in r.text


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["mode"] == "shadow"


def test_register_intent_and_fetch(client):
    r = client.post(
        "/intent",
        json={"agent_id": "a1", "goal": "pay invoices", "allowed_tools": ["money_transfer"]},
    )
    assert r.status_code == 200
    run_id = r.json()["run_id"]

    got = client.get(f"/intent/{run_id}")
    assert got.status_code == 200
    assert got.json()["allowed_tools"] == ["money_transfer"]


def test_check_allows_within_limit(client):
    run_id = client.post(
        "/intent", json={"agent_id": "a1", "goal": "g", "allowed_tools": ["money_transfer"]}
    ).json()["run_id"]

    r = client.post(
        "/check",
        json={
            "agent_id": "a1",
            "run_id": run_id,
            "action": "money_transfer",
            "parameters": {"recipient": "acme", "amount": 100, "currency": "EUR"},
        },
    )
    body = r.json()
    assert body["decision"] == "allow"
    assert body["allowed"] is True
    assert body["seq"] == 1
    assert len(body["hash"]) == 64


def test_spend_over_limit_needs_approval_in_enforce(enforce_client):
    run_id = enforce_client.post(
        "/intent", json={"agent_id": "a1", "goal": "g", "allowed_tools": ["money_transfer"]}
    ).json()["run_id"]

    r = enforce_client.post(
        "/check",
        json={
            "agent_id": "a1",
            "run_id": run_id,
            "action": "money_transfer",
            "parameters": {"amount": 5000, "currency": "EUR"},
        },
    )
    body = r.json()
    assert body["decision"] == "needs_approval"
    assert body["allowed"] is False
    assert body["approval_id"]


def test_out_of_scope_action_blocked_by_intent(enforce_client):
    run_id = enforce_client.post(
        "/intent", json={"agent_id": "a1", "goal": "g", "allowed_tools": ["money_transfer"]}
    ).json()["run_id"]

    # send_email is on the global allow-list but NOT in this run's intent scope.
    r = enforce_client.post(
        "/check",
        json={"agent_id": "a1", "run_id": run_id, "action": "send_email", "parameters": {}},
    )
    body = r.json()
    assert body["decision"] == "block"
    assert body["allowed"] is False
    assert any(m["type"] == "intent_scope" for m in body["matched_policies"])


def test_approve_resolves_pending_approval(enforce_client):
    run_id = enforce_client.post(
        "/intent", json={"agent_id": "a1", "goal": "g", "allowed_tools": ["money_transfer"]}
    ).json()["run_id"]
    approval_id = enforce_client.post(
        "/check",
        json={
            "agent_id": "a1",
            "run_id": run_id,
            "action": "money_transfer",
            "parameters": {"amount": 9000},
        },
    ).json()["approval_id"]

    r = enforce_client.post(
        "/approve",
        json={"approval_id": approval_id, "decision": "approve", "approver": "alice"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "approved"


def test_traces_and_verify(client):
    client.post(
        "/check",
        json={"agent_id": "a1", "action": "read_file", "parameters": {"path": "/tmp/x"}},
    )
    traces = client.get("/traces").json()
    assert len(traces) == 1
    assert traces[0]["action"] == "read_file"

    verify = client.get("/audit/verify").json()
    assert verify["ok"] is True
    assert verify["count"] == 1


def test_policies_endpoint(client):
    body = client.get("/policies").json()
    assert body["mode"] == "shadow"
    ids = {p["id"] for p in body["policies"]}
    assert {"deny-dangerous", "allowed-tools", "transfer-spend-limit"} <= ids
