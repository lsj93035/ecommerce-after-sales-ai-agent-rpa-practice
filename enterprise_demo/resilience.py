"""Small, deterministic resilience policies for enterprise adapters.

The local gateway itself has no remote dependency, so these helpers are tested
as the adapter-layer policy that will wrap CRM/order/RAGFlow calls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    retryable: bool = True


def call_with_retry(fn: Callable[[], T], policy: RetryPolicy) -> tuple[T, int]:
    """Retry only when the adapter marks the operation as safe to retry."""
    attempts = 0
    while True:
        attempts += 1
        try:
            return fn(), attempts
        except Exception:
            if not policy.retryable or attempts >= max(1, policy.max_attempts):
                raise


def degraded_result(trace_id: str, reason: str) -> dict[str, str | bool]:
    """Return a safe, explainable fallback instead of inventing an answer."""
    return {
        "trace_id": trace_id,
        "degraded": True,
        "human_required": True,
        "reason": reason,
    }
