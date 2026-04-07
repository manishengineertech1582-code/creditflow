"""Transport-level request guards for local and production-boundary runtimes."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from threading import RLock
from time import monotonic


@dataclass(slots=True)
class InMemoryRateLimiter:
    """Simple per-key rolling-window rate limiter."""

    max_requests: int
    window_seconds: int
    _events: dict[str, deque[float]] = field(default_factory=dict)
    _lock: RLock = field(default_factory=RLock)

    def allow(self, key: str) -> bool:
        """Return whether the key is within its configured request budget."""

        now = monotonic()
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            cutoff = now - self.window_seconds
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True
