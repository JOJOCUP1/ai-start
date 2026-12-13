"""Tests for the hash-chained audit store."""

from __future__ import annotations

from sqlalchemy import select

from atr_engine.audit import GENESIS, AuditStore
from atr_engine.db import AuditLog, Database


def make_store() -> tuple[Database, AuditStore]:
    db = Database("sqlite://")
    db.create_all()
    return db, AuditStore(db.session_factory)


def append_n(store: AuditStore, n: int) -> None:
    for i in range(n):
        store.append(
            agent_id="a",
            run_id="r",
            action=f"act{i}",
            parameters={"i": i},
            decision="allow",
            allowed=True,
            mode="shadow",
            would_block=False,
            reason="ok",
            matched_policies=[],
            severity="low",
        )


def test_chain_links_and_verifies():
    db, store = make_store()
    append_n(store, 3)

    res = store.verify()
    assert res["ok"] is True
    assert res["count"] == 3

    with db.session() as s:
        rows = list(s.execute(select(AuditLog).order_by(AuditLog.seq.asc())).scalars().all())
    assert [r.seq for r in rows] == [1, 2, 3]
    assert rows[0].prev_hash == GENESIS
    assert rows[1].prev_hash == rows[0].hash
    assert rows[2].prev_hash == rows[1].hash


def test_tampering_with_a_record_is_detected():
    db, store = make_store()
    append_n(store, 3)
    assert store.verify()["ok"] is True

    with db.session() as s:
        row = s.execute(select(AuditLog).where(AuditLog.seq == 2)).scalar_one()
        row.reason = "silently changed"
        s.commit()

    res = store.verify()
    assert res["ok"] is False
    assert res["broken_at_seq"] == 2


def test_deleting_a_record_breaks_the_chain():
    db, store = make_store()
    append_n(store, 3)

    with db.session() as s:
        row = s.execute(select(AuditLog).where(AuditLog.seq == 2)).scalar_one()
        s.delete(row)
        s.commit()

    res = store.verify()
    assert res["ok"] is False
    # seq 3 now points at a prev_hash that no longer matches its predecessor.
    assert res["broken_at_seq"] == 3
