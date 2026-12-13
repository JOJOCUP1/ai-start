"""Intent Contract store.

At the start of a run an agent declares *what it is allowed to do* (a goal + a
set of allowed tools). The policy engine checks every action against this
contract; an action outside the declared scope is treated as drift / possible
prompt-injection and blocked. The semantic "does this action match the goal?"
judgement is added in M4 (local-LLM guard) — M1 enforces the deterministic
scope part.
"""

from __future__ import annotations

from typing import Any

from ..db import IntentContract
from ..util import new_id, now_iso


class IntentStore:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    def create(
        self,
        *,
        agent_id: str,
        goal: str,
        allowed_tools: list[str] | None = None,
        constraints: dict[str, Any] | None = None,
        run_id: str | None = None,
    ) -> IntentContract:
        with self._sf() as s:
            rid = run_id or new_id()
            existing = s.get(IntentContract, rid)
            if existing is not None:
                existing.agent_id = agent_id
                existing.goal = goal
                existing.allowed_tools = list(allowed_tools or [])
                existing.constraints = dict(constraints or {})
                existing.status = "active"
                row = existing
            else:
                row = IntentContract(
                    run_id=rid,
                    agent_id=agent_id,
                    goal=goal,
                    allowed_tools=list(allowed_tools or []),
                    constraints=dict(constraints or {}),
                    created_at=now_iso(),
                    status="active",
                )
                s.add(row)
            s.commit()
            s.refresh(row)
            return row

    def get(self, run_id: str) -> IntentContract | None:
        with self._sf() as s:
            return s.get(IntentContract, run_id)

    def list(self, agent_id: str | None = None, limit: int = 100) -> list[IntentContract]:
        from sqlalchemy import select

        stmt = select(IntentContract)
        if agent_id:
            stmt = stmt.where(IntentContract.agent_id == agent_id)
        stmt = stmt.order_by(IntentContract.created_at.desc()).limit(limit)
        with self._sf() as s:
            return list(s.execute(stmt).scalars().all())
