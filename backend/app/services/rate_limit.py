from __future__ import annotations
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple


class SlidingWindowLimiter:
    def __init__(self, limit_per_minute: int = 150):
        self.limit = max(30, limit_per_minute)
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def allow(self, client_key: str) -> Tuple[bool, int]:
        now = time.monotonic()
        window_start = now - 60.0
        q = self._buckets[client_key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.limit:
            return False, max(1, int(60 - (now - q[0])))
        q.append(now)
        if len(self._buckets) > 5000:
            stale = [k for k, dq in self._buckets.items() if not dq or dq[-1] < window_start]
            for k in stale[:2000]:
                self._buckets.pop(k, None)
        return True, 0
