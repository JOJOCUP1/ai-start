"""FastAPI application factory — wires the engine together and exposes the HTTP API.

Endpoints (M1):
    GET  /health            liveness + active mode
    POST /check             evaluate an intended action -> allow|block|needs_approval
    POST /intent            register an Intent Contract for a run
    GET  /intent/{run_id}   fetch a run's contract
    GET  /intents           list contracts
    POST /approve           resolve a pending approval
    GET  /approvals         list approvals (optionally by status)
    GET  /approvals/{id}    fetch an approval
    GET  /traces            list audit records (filterable)
    GET  /traces/{run_id}   ordered actions for one run
    GET  /audit/verify      verify the hash-chain integrity
    GET  /policies          show loaded policies + mode
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse

# The control-plane dashboard (a single self-contained HTML file, no external
# CDNs — on-brand for a privacy-first product) lives at <repo>/dashboard.
_DASHBOARD_FILE = Path(__file__).resolve().parents[2] / "dashboard" / "index.html"

from . import __version__
from .approval import ApprovalStore
from .audit import AuditStore
from .config import Settings
from .counters import build_counters
from .db import Approval, AuditLog, Database, IntentContract
from .intent import IntentStore
from .models import (
    ApprovalRecord,
    ApproveRequest,
    CheckRequest,
    CheckResponse,
    Decision,
    DECISION_SEVERITY,
    IntentRequest,
    IntentResponse,
    Mode,
    PolicyMatch,
    TraceRecord,
    VerifyResponse,
)
from .policy import PolicyEngine, load_policies


def _apply_mode(decision: Decision, mode: Mode) -> tuple[bool, bool]:
    """Map a policy verdict to (allowed, would_block) given the enforcement mode."""
    would_block = decision != Decision.ALLOW
    if mode == Mode.ENFORCE:
        allowed = decision == Decision.ALLOW
    else:  # shadow: never actually blocks, only records what it *would* do
        allowed = True
    return allowed, would_block


def _overall_severity(matches: list[dict]) -> str:
    if not matches:
        return "low"
    worst = max(matches, key=lambda m: DECISION_SEVERITY[Decision(m["decision"])])
    return worst["severity"]


# --------------------------------------------------------------------------- #
# ORM -> wire-model converters
# --------------------------------------------------------------------------- #
def _intent_to_model(row: IntentContract) -> IntentResponse:
    return IntentResponse(
        run_id=row.run_id,
        agent_id=row.agent_id,
        goal=row.goal,
        allowed_tools=row.allowed_tools,
        constraints=row.constraints,
        created_at=row.created_at,
        status=row.status,
    )


def _approval_to_model(row: Approval) -> ApprovalRecord:
    return ApprovalRecord(
        approval_id=row.approval_id,
        run_id=row.run_id,
        agent_id=row.agent_id,
        action=row.action,
        parameters=row.parameters,
        reason=row.reason,
        status=row.status,
        approver=row.approver,
        note=row.note,
        created_at=row.created_at,
        resolved_at=row.resolved_at,
    )


def _trace_to_model(row: AuditLog) -> TraceRecord:
    return TraceRecord(
        trace_id=row.trace_id,
        seq=row.seq,
        ts=row.ts,
        agent_id=row.agent_id,
        run_id=row.run_id,
        action=row.action,
        parameters=row.parameters,
        decision=row.decision,
        allowed=row.allowed,
        mode=row.mode,
        would_block=row.would_block,
        reason=row.reason,
        matched_policies=[PolicyMatch(**m) for m in row.matched_policies],
        severity=row.severity,
        prev_hash=row.prev_hash,
        hash=row.hash,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    db = Database(settings.database_url)
    db.create_all()

    counters = build_counters(settings.redis_url)
    policy_set = load_policies(settings.policy_file)
    policy_engine = PolicyEngine(policy_set, counters)

    audit_store = AuditStore(db.session_factory)
    intent_store = IntentStore(db.session_factory)
    approval_store = ApprovalStore(db.session_factory)

    app = FastAPI(
        title="Agent Trust Runtime — Engine",
        version=__version__,
        description=(
            "Privacy-first runtime layer: intercepts agent actions, checks them "
            "against policies, and records a tamper-evident audit trail."
        ),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Expose internals for tests / introspection.
    app.state.settings = settings
    app.state.db = db
    app.state.policy_engine = policy_engine
    app.state.audit_store = audit_store

    # ----------------------------------------------------------------- #
    @app.get("/")
    def index() -> dict:
        """Root index — points humans at the docs and lists the API surface."""
        return {
            "service": settings.service_name,
            "version": __version__,
            "mode": settings.mode,
            "dashboard": "/dashboard",
            "docs": "/docs",
            "openapi": "/openapi.json",
            "endpoints": [
                "POST /check",
                "POST /intent",
                "GET  /intent/{run_id}",
                "GET  /intents",
                "POST /approve",
                "GET  /approvals",
                "GET  /approvals/{approval_id}",
                "GET  /traces",
                "GET  /traces/{run_id}",
                "GET  /audit/verify",
                "GET  /policies",
                "GET  /health",
            ],
        }

    @app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
    def dashboard() -> FileResponse:
        """Serve the control-plane dashboard (Live Activity, Approvals, Policies)."""
        if not _DASHBOARD_FILE.exists():
            raise HTTPException(status_code=404, detail="dashboard not built")
        return FileResponse(str(_DASHBOARD_FILE), media_type="text/html")

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "service": settings.service_name,
            "version": __version__,
            "mode": settings.mode,
            "policies": len(policy_set.policies),
            "policy_source": policy_set.source,
        }

    @app.post("/check", response_model=CheckResponse)
    def check(req: CheckRequest) -> CheckResponse:
        mode = req.mode or Mode(settings.mode)
        intent = intent_store.get(req.run_id) if req.run_id else None

        result = policy_engine.evaluate(req, intent)
        allowed, would_block = _apply_mode(result.decision, mode)
        policy_engine.record_spend(req, allowed)

        approval_id: str | None = None
        if result.decision == Decision.NEEDS_APPROVAL and not allowed:
            appr = approval_store.create(
                agent_id=req.agent_id,
                run_id=req.run_id,
                action=req.action,
                parameters=req.parameters,
                reason=result.reason,
            )
            approval_id = appr.approval_id

        row = audit_store.append(
            agent_id=req.agent_id,
            run_id=req.run_id,
            action=req.action,
            parameters=req.parameters,
            decision=result.decision.value,
            allowed=allowed,
            mode=mode.value,
            would_block=would_block,
            reason=result.reason,
            matched_policies=result.matches,
            severity=_overall_severity(result.matches),
        )

        return CheckResponse(
            trace_id=row.trace_id,
            seq=row.seq,
            decision=result.decision,
            allowed=allowed,
            mode=mode,
            would_block=would_block,
            reason=result.reason,
            matched_policies=[PolicyMatch(**m) for m in result.matches],
            approval_id=approval_id,
            hash=row.hash,
        )

    @app.post("/intent", response_model=IntentResponse)
    def register_intent(req: IntentRequest) -> IntentResponse:
        row = intent_store.create(
            agent_id=req.agent_id,
            goal=req.goal,
            allowed_tools=req.allowed_tools,
            constraints=req.constraints,
            run_id=req.run_id,
        )
        return _intent_to_model(row)

    @app.get("/intent/{run_id}", response_model=IntentResponse)
    def get_intent(run_id: str) -> IntentResponse:
        row = intent_store.get(run_id)
        if row is None:
            raise HTTPException(status_code=404, detail="intent contract not found")
        return _intent_to_model(row)

    @app.get("/intents", response_model=list[IntentResponse])
    def list_intents(agent_id: str | None = None, limit: int = 100) -> list[IntentResponse]:
        return [_intent_to_model(r) for r in intent_store.list(agent_id, limit)]

    @app.post("/approve", response_model=ApprovalRecord)
    def approve(req: ApproveRequest) -> ApprovalRecord:
        row = approval_store.resolve(
            req.approval_id, req.decision.value, req.approver, req.note
        )
        if row is None:
            raise HTTPException(status_code=404, detail="approval not found")
        return _approval_to_model(row)

    @app.get("/approvals", response_model=list[ApprovalRecord])
    def list_approvals(status: str | None = None, limit: int = 100) -> list[ApprovalRecord]:
        return [_approval_to_model(r) for r in approval_store.list(status, limit)]

    @app.get("/approvals/{approval_id}", response_model=ApprovalRecord)
    def get_approval(approval_id: str) -> ApprovalRecord:
        row = approval_store.get(approval_id)
        if row is None:
            raise HTTPException(status_code=404, detail="approval not found")
        return _approval_to_model(row)

    @app.get("/traces", response_model=list[TraceRecord])
    def list_traces(
        agent_id: str | None = None,
        run_id: str | None = None,
        action: str | None = None,
        limit: int = 100,
    ) -> list[TraceRecord]:
        rows = audit_store.list(agent_id=agent_id, run_id=run_id, action=action, limit=limit)
        return [_trace_to_model(r) for r in rows]

    @app.get("/traces/{run_id}", response_model=list[TraceRecord])
    def run_trace(run_id: str) -> list[TraceRecord]:
        return [_trace_to_model(r) for r in audit_store.get_run(run_id)]

    @app.get("/audit/verify", response_model=VerifyResponse)
    def verify_audit() -> VerifyResponse:
        return VerifyResponse(**audit_store.verify())

    @app.get("/policies")
    def list_policies() -> dict:
        out = []
        for p in policy_set.policies:
            d = asdict(p)
            d.pop("raw", None)
            out.append(d)
        return {"mode": settings.mode, "source": policy_set.source, "policies": out}

    return app
