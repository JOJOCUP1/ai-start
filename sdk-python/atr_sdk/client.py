"""The interceptor client.

``TrustRuntime`` talks to the engine over HTTP. ``guard`` is a decorator that
intercepts a tool call, asks the engine for a verdict, and only invokes the real
function when the action is allowed.

For tests and the in-process demo you can pass any object with httpx-compatible
``.get``/``.post`` methods as ``client`` (e.g. ``fastapi.testclient.TestClient``),
so no network or running server is required.
"""

from __future__ import annotations

import functools
import inspect
from contextvars import ContextVar
from typing import Any, Callable

import httpx

from .exceptions import ActionBlocked, ApprovalRequired, TrustRuntimeError
from .models import CheckResult

# Tracks the "current run" so @guard can attach actions to it automatically.
_ACTIVE_RUN: ContextVar[str | None] = ContextVar("atr_active_run", default=None)


def _bind_params(sig: inspect.Signature, args: tuple, kwargs: dict) -> dict[str, Any]:
    """Turn a call's positional/keyword args into a flat, JSON-friendly dict."""
    try:
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        arguments = bound.arguments
    except TypeError:
        arguments = dict(kwargs)

    out: dict[str, Any] = {}
    for name, param in sig.parameters.items():
        if name in ("self", "cls") or name not in arguments:
            continue
        value = arguments[name]
        if param.kind is inspect.Parameter.VAR_KEYWORD and isinstance(value, dict):
            out.update(value)  # flatten **kwargs
        elif param.kind is inspect.Parameter.VAR_POSITIONAL:
            out[name] = list(value)  # *args -> list
        else:
            out[name] = value
    return out


class Run:
    """A handle to a registered run; also a context manager that scopes actions."""

    def __init__(self, runtime: "TrustRuntime", run_id: str, goal: str, allowed_tools: list[str]):
        self.runtime = runtime
        self.run_id = run_id
        self.goal = goal
        self.allowed_tools = allowed_tools
        self._token = None

    def check(self, action: str, parameters: dict[str, Any] | None = None) -> CheckResult:
        return self.runtime.check(action, parameters or {}, run_id=self.run_id)

    def __enter__(self) -> "Run":
        self._token = _ACTIVE_RUN.set(self.run_id)
        return self

    def __exit__(self, *exc: object) -> bool:
        if self._token is not None:
            _ACTIVE_RUN.reset(self._token)
            self._token = None
        return False


class TrustRuntime:
    def __init__(
        self,
        engine_url: str = "http://127.0.0.1:8000",
        agent_id: str = "default-agent",
        *,
        mode: str | None = None,
        client: Any | None = None,
        timeout: float = 5.0,
        fail_closed: bool = True,
    ) -> None:
        """
        Args:
            engine_url: base URL of the engine (ignored if ``client`` is given).
            agent_id:   stable id reported to the engine.
            mode:       optional per-request mode override ("shadow"/"enforce").
            client:     pre-built HTTP client (httpx.Client or TestClient).
            timeout:    request timeout, seconds.
            fail_closed: if the engine is unreachable, treat actions as blocked
                         (True) rather than allowed (False).
        """
        self.engine_url = engine_url.rstrip("/")
        self.agent_id = agent_id
        self.mode = mode
        self.fail_closed = fail_closed
        if client is not None:
            self._client = client
            self._owns_client = False
        else:
            self._client = httpx.Client(base_url=self.engine_url, timeout=timeout)
            self._owns_client = True

    # -- lifecycle ---------------------------------------------------------- #
    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "TrustRuntime":
        return self

    def __exit__(self, *exc: object) -> bool:
        self.close()
        return False

    # -- intent ------------------------------------------------------------- #
    def start_run(
        self,
        goal: str,
        allowed_tools: tuple[str, ...] | list[str] = (),
        constraints: dict[str, Any] | None = None,
        run_id: str | None = None,
        set_active: bool = True,
    ) -> Run:
        """Register an Intent Contract and (by default) make it the active run."""
        payload: dict[str, Any] = {
            "agent_id": self.agent_id,
            "goal": goal,
            "allowed_tools": list(allowed_tools),
            "constraints": constraints or {},
        }
        if run_id:
            payload["run_id"] = run_id
        data = self._post("/intent", payload)
        run = Run(self, data["run_id"], data.get("goal", goal), data.get("allowed_tools", []))
        if set_active:
            _ACTIVE_RUN.set(run.run_id)
        return run

    # -- the core check ----------------------------------------------------- #
    def check(
        self,
        action: str,
        parameters: dict[str, Any] | None = None,
        run_id: str | None = None,
    ) -> CheckResult:
        rid = run_id or _ACTIVE_RUN.get()
        payload: dict[str, Any] = {
            "agent_id": self.agent_id,
            "action": action,
            "parameters": parameters or {},
        }
        if rid:
            payload["run_id"] = rid
        if self.mode:
            payload["mode"] = self.mode
        try:
            data = self._post("/check", payload)
        except httpx.RequestError as e:
            return self._on_unreachable(str(e))
        return CheckResult.from_dict(data)

    def guard(self, tool: str | None = None) -> Callable:
        """Decorator: intercept a tool call and only run it if the engine allows."""

        def decorator(fn: Callable) -> Callable:
            tool_name = tool or fn.__name__
            sig = inspect.signature(fn)

            @functools.wraps(fn)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                params = _bind_params(sig, args, kwargs)
                result = self.check(tool_name, params)
                if result.allowed:
                    return fn(*args, **kwargs)
                if result.needs_approval:
                    raise ApprovalRequired(result)
                raise ActionBlocked(result)

            wrapper.__atr_tool__ = tool_name  # type: ignore[attr-defined]
            return wrapper

        return decorator

    # -- convenience read APIs --------------------------------------------- #
    def traces(self, **params: Any) -> list[dict[str, Any]]:
        return self._get("/traces", {k: v for k, v in params.items() if v is not None})

    def run_trace(self, run_id: str) -> list[dict[str, Any]]:
        return self._get(f"/traces/{run_id}")

    def verify_audit(self) -> dict[str, Any]:
        return self._get("/audit/verify")

    def approvals(self, status: str | None = None) -> list[dict[str, Any]]:
        return self._get("/approvals", {"status": status} if status else None)

    def resolve_approval(
        self,
        approval_id: str,
        decision: str,
        approver: str | None = None,
        note: str | None = None,
    ) -> dict[str, Any]:
        return self._post(
            "/approve",
            {
                "approval_id": approval_id,
                "decision": decision,
                "approver": approver,
                "note": note,
            },
        )

    # -- internals ---------------------------------------------------------- #
    def _post(self, path: str, json: dict[str, Any]) -> Any:
        resp = self._client.post(path, json=json)
        self._raise_for_status(resp)
        return resp.json()

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        resp = self._client.get(path, params=params or {})
        self._raise_for_status(resp)
        return resp.json()

    @staticmethod
    def _raise_for_status(resp: httpx.Response) -> None:
        if resp.status_code >= 400:
            raise TrustRuntimeError(f"engine returned {resp.status_code}: {resp.text}")

    def _on_unreachable(self, err: str) -> CheckResult:
        if self.fail_closed:
            return CheckResult(
                trace_id="",
                seq=0,
                decision="block",
                allowed=False,
                mode=self.mode or "unknown",
                would_block=True,
                reason=f"engine unreachable (fail-closed): {err}",
            )
        return CheckResult(
            trace_id="",
            seq=0,
            decision="allow",
            allowed=True,
            mode=self.mode or "unknown",
            would_block=False,
            reason=f"engine unreachable (fail-open): {err}",
        )
