"""Append-only, SHA-256 hash-chained audit store.

Each record's hash covers its own content **plus the previous record's hash**::

    hash(n) = SHA256( canonical_json( fields(n) + prev_hash = hash(n-1) ) )

so altering, reordering, or deleting any record breaks every hash from that
point onward. ``verify()`` recomputes the whole chain and reports the first
break. This is what lets a regulated customer prove what the agent did and that
the log was not edited after the fact.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import select

from ..db import AuditLog
from ..util import new_id, now_iso

GENESIS = "0" * 64

# The exact fields (and order is irrelevant — we sort keys) covered by the hash.
HASHED_FIELDS = (
    "seq",
    "ts",
    "agent_id",
    "run_id",
    "action",
    "parameters",
    "decision",
    "allowed",
    "mode",
    "would_block",
    "reason",
    "matched_policies",
    "severity",
    "prev_hash",
    "trace_id",
)


def canonical_hash(record: dict[str, Any]) -> str:
    """Deterministic SHA-256 over a record's hashed fields."""
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _hash_input(row: AuditLog) -> dict[str, Any]:
    return {field: getattr(row, field) for field in HASHED_FIELDS}


class AuditStore:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    def append(
        self,
        *,
        agent_id: str,
        run_id: str | None,
        action: str,
        parameters: dict[str, Any],
        decision: str,
        allowed: bool,
        mode: str,
        would_block: bool,
        reason: str,
        matched_policies: list[dict[str, Any]],
        severity: str,
    ) -> AuditLog:
        with self._sf() as s:
            last = s.execute(
                select(AuditLog).order_by(AuditLog.seq.desc()).limit(1)
            ).scalar_one_or_none()
            seq = (last.seq + 1) if last else 1
            prev_hash = last.hash if last else GENESIS

            fields: dict[str, Any] = {
                "seq": seq,
                "ts": now_iso(),
                "agent_id": agent_id,
                "run_id": run_id,
                "action": action,
                "parameters": parameters,
                "decision": decision,
                "allowed": allowed,
                "mode": mode,
                "would_block": would_block,
                "reason": reason,
                "matched_policies": matched_policies,
                "severity": severity,
                "prev_hash": prev_hash,
                "trace_id": new_id(),
            }
            row = AuditLog(**fields, hash=canonical_hash(fields))
            s.add(row)
            s.commit()
            s.refresh(row)
            return row

    def list(
        self,
        agent_id: str | None = None,
        run_id: str | None = None,
        action: str | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        stmt = select(AuditLog)
        if agent_id:
            stmt = stmt.where(AuditLog.agent_id == agent_id)
        if run_id:
            stmt = stmt.where(AuditLog.run_id == run_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        stmt = stmt.order_by(AuditLog.seq.desc()).limit(limit)
        with self._sf() as s:
            return list(s.execute(stmt).scalars().all())

    def get_run(self, run_id: str) -> list[AuditLog]:
        with self._sf() as s:
            return list(
                s.execute(
                    select(AuditLog)
                    .where(AuditLog.run_id == run_id)
                    .order_by(AuditLog.seq.asc())
                )
                .scalars()
                .all()
            )

    def verify(self) -> dict[str, Any]:
        with self._sf() as s:
            rows = list(
                s.execute(select(AuditLog).order_by(AuditLog.seq.asc())).scalars().all()
            )
        prev = GENESIS
        for row in rows:
            if row.prev_hash != prev:
                return {
                    "ok": False,
                    "count": len(rows),
                    "broken_at_seq": row.seq,
                    "detail": f"prev_hash mismatch at seq {row.seq}: chain broken",
                }
            if canonical_hash(_hash_input(row)) != row.hash:
                return {
                    "ok": False,
                    "count": len(rows),
                    "broken_at_seq": row.seq,
                    "detail": f"hash mismatch at seq {row.seq}: record was modified",
                }
            prev = row.hash
        return {
            "ok": True,
            "count": len(rows),
            "broken_at_seq": None,
            "detail": f"verified {len(rows)} records",
        }
