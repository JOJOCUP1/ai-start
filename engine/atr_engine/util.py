"""Tiny shared helpers."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone


def now_iso() -> str:
    """UTC timestamp in ISO-8601, e.g. ``2026-05-31T12:00:00.123456+00:00``."""
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    """A short, URL-safe unique id (uuid4 hex)."""
    return uuid.uuid4().hex
