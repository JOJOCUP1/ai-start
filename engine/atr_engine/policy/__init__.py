"""Deterministic policy layer (the fast, <5ms tier).

The local-LLM semantic guard (milestone M4) sits *behind* this: deterministic
rules run first and only escalate to the judge on suspicion or high stakes.
"""

from .engine import EvalResult, PolicyEngine
from .loader import Policy, PolicySet, load_policies

__all__ = [
    "PolicyEngine",
    "EvalResult",
    "Policy",
    "PolicySet",
    "load_policies",
]
