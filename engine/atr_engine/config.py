"""Runtime configuration, read from environment variables (prefix ``ATR_``).

Everything has a safe, zero-dependency default so the engine runs locally with
nothing but Python installed:
  * SQLite for storage,
  * in-memory counters (no Redis required),
  * ``shadow`` mode (never actually blocks).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Repo root is two levels up from this file: <root>/engine/atr_engine/config.py
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY_FILE = str(_REPO_ROOT / "policies" / "default.yaml")

VALID_MODES = ("shadow", "enforce")


@dataclass(frozen=True)
class Settings:
    """Immutable engine settings."""

    mode: str = "shadow"
    database_url: str = "sqlite:///./atr.db"
    redis_url: str | None = None
    policy_file: str = DEFAULT_POLICY_FILE
    service_name: str = "agent-trust-runtime"
    host: str = "127.0.0.1"
    port: int = 8000

    def __post_init__(self) -> None:
        if self.mode not in VALID_MODES:
            raise ValueError(
                f"invalid ATR_MODE {self.mode!r}; expected one of {VALID_MODES}"
            )

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mode=os.getenv("ATR_MODE", "shadow").strip().lower(),
            database_url=os.getenv("ATR_DATABASE_URL", "sqlite:///./atr.db"),
            redis_url=os.getenv("ATR_REDIS_URL") or None,
            policy_file=os.getenv("ATR_POLICY_FILE", DEFAULT_POLICY_FILE),
            service_name=os.getenv("ATR_SERVICE_NAME", "agent-trust-runtime"),
            host=os.getenv("ATR_HOST", "127.0.0.1"),
            port=int(os.getenv("ATR_PORT", "8000")),
        )
