"""Agent Trust Runtime — engine.

Privacy-first runtime layer that intercepts AI agent actions, checks them against
policies before execution, and records a tamper-evident audit trail.

This package implements milestone M1:
  * deterministic policy engine (allow/deny list, spend limit, rate limit),
  * Intent Contract registration + deterministic scope checking,
  * append-only, SHA-256 hash-chained audit log.
"""

from .config import Settings

__all__ = ["Settings", "__version__"]
__version__ = "0.1.0"
