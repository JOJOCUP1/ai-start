"""Spend / rate counters with a windowing scheme.

These live on the hot path, so the default is a pure in-memory implementation
(microseconds). Redis is used when ``ATR_REDIS_URL`` is set and reachable so
counters survive restarts and span multiple engine processes.

Windows:
  * ``per_run``     -> keyed by run, never expires within the run.
  * ``per_minute``  -> 60s tumbling bucket.
  * ``per_hour``    -> 3600s tumbling bucket.
  * ``per_day``     -> 86400s tumbling bucket.
"""

from __future__ import annotations

import time
from typing import Protocol

_WINDOW_SECONDS = {
    "per_minute": 60,
    "per_hour": 3600,
    "per_day": 86400,
}


def window_key(base: str, window: str, now: float | None = None) -> tuple[str, int | None]:
    """Return the storage key + TTL (seconds) for a logical counter + window."""
    if window == "per_run":
        return base, None
    secs = _WINDOW_SECONDS.get(window)
    if secs is None:
        raise ValueError(f"unknown window {window!r}")
    now = time.time() if now is None else now
    bucket = int(now // secs)
    # TTL slightly longer than the window so a bucket is readable for its lifetime.
    return f"{base}:{window}:{bucket}", secs * 2


class Counters(Protocol):
    def incr(self, key: str, amount: float, ttl: int | None = None) -> float: ...
    def get(self, key: str) -> float: ...
    def reset(self, key: str) -> None: ...


class InMemoryCounters:
    """Process-local counters. Good enough for single-process dev and tests."""

    def __init__(self) -> None:
        self._values: dict[str, float] = {}
        self._expiry: dict[str, float] = {}

    def _purge(self, key: str) -> None:
        exp = self._expiry.get(key)
        if exp is not None and exp <= time.time():
            self._values.pop(key, None)
            self._expiry.pop(key, None)

    def incr(self, key: str, amount: float, ttl: int | None = None) -> float:
        self._purge(key)
        self._values[key] = self._values.get(key, 0.0) + amount
        if ttl is not None and key not in self._expiry:
            self._expiry[key] = time.time() + ttl
        return self._values[key]

    def get(self, key: str) -> float:
        self._purge(key)
        return self._values.get(key, 0.0)

    def reset(self, key: str) -> None:
        self._values.pop(key, None)
        self._expiry.pop(key, None)


class RedisCounters:
    """Redis-backed counters using INCRBYFLOAT + EXPIRE."""

    def __init__(self, client) -> None:  # client: redis.Redis
        self._r = client

    def incr(self, key: str, amount: float, ttl: int | None = None) -> float:
        val = self._r.incrbyfloat(key, amount)
        if ttl is not None:
            self._r.expire(key, ttl, nx=True)
        return float(val)

    def get(self, key: str) -> float:
        val = self._r.get(key)
        return float(val) if val is not None else 0.0

    def reset(self, key: str) -> None:
        self._r.delete(key)


def build_counters(redis_url: str | None) -> Counters:
    """Return a Redis counter store if reachable, else in-memory."""
    if not redis_url:
        return InMemoryCounters()
    try:  # pragma: no cover - exercised only when redis is installed/running
        import redis  # type: ignore

        client = redis.Redis.from_url(redis_url, decode_responses=True)
        client.ping()
        return RedisCounters(client)
    except Exception:
        # Fail open to in-memory: counters are an optimization, not the source
        # of truth. The audit log still records everything.
        return InMemoryCounters()
