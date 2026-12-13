"""Approval records for high-stakes actions."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from ..db import Approval
from ..util import new_id, now_iso


class ApprovalStore:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    def create(
        self,
        *,
        agent_id: str,
        run_id: str | None,
        action: str,
        parameters: dict[str, Any],
        reason: str,
    ) -> Approval:
        with self._sf() as s:
            row = Approval(
                approval_id=new_id(),
                run_id=run_id,
                agent_id=agent_id,
                action=action,
                parameters=parameters,
                reason=reason,
                status="pending",
                created_at=now_iso(),
            )
            s.add(row)
            s.commit()
            s.refresh(row)
            return row

    def resolve(
        self,
        approval_id: str,
        decision: str,
        approver: str | None = None,
        note: str | None = None,
    ) -> Approval | None:
        with self._sf() as s:
            row = s.get(Approval, approval_id)
            if row is None:
                return None
            row.status = "approved" if decision == "approve" else "rejected"
            row.approver = approver
            row.note = note
            row.resolved_at = now_iso()
            s.commit()
            s.refresh(row)
            return row

    def get(self, approval_id: str) -> Approval | None:
        with self._sf() as s:
            return s.get(Approval, approval_id)

    def list(self, status: str | None = None, limit: int = 100) -> list[Approval]:
        stmt = select(Approval)
        if status:
            stmt = stmt.where(Approval.status == status)
        stmt = stmt.order_by(Approval.created_at.desc()).limit(limit)
        with self._sf() as s:
            return list(s.execute(stmt).scalars().all())
