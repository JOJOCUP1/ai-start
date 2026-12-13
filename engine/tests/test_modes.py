"""Shadow vs enforce semantics, including per-request override."""

from __future__ import annotations


def _check_over_limit(client, mode_in_body=None):
    run_id = client.post(
        "/intent", json={"agent_id": "a1", "goal": "g", "allowed_tools": ["money_transfer"]}
    ).json()["run_id"]
    payload = {
        "agent_id": "a1",
        "run_id": run_id,
        "action": "money_transfer",
        "parameters": {"amount": 5000},
    }
    if mode_in_body:
        payload["mode"] = mode_in_body
    return client.post("/check", json=payload).json()


def test_shadow_records_but_never_blocks(client):
    body = _check_over_limit(client)
    assert body["decision"] == "needs_approval"  # what it *would* do
    assert body["allowed"] is True  # ...but shadow lets it through
    assert body["would_block"] is True


def test_enforce_blocks(enforce_client):
    body = _check_over_limit(enforce_client)
    assert body["decision"] == "needs_approval"
    assert body["allowed"] is False
    assert body["would_block"] is True


def test_per_request_mode_override(client):
    # Engine default is shadow, but the request asks for enforce.
    body = _check_over_limit(client, mode_in_body="enforce")
    assert body["mode"] == "enforce"
    assert body["allowed"] is False


def test_deny_in_shadow_is_logged_not_blocked(client):
    body = client.post(
        "/check",
        json={"agent_id": "a1", "action": "drop_database", "parameters": {}},
    ).json()
    assert body["decision"] == "block"
    assert body["allowed"] is True  # shadow
    assert body["would_block"] is True
