"""Human-in-the-loop approval store.

M1 ships the storage + endpoints (create on ``needs_approval``, resolve via
``POST /approve``, list pending). The full pause/resume flow — agent blocks,
notification fires, run resumes on approval — lands in M3.
"""

from .store import ApprovalStore

__all__ = ["ApprovalStore"]
