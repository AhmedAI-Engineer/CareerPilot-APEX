from __future__ import annotations
import time
from typing import Any, Dict, Optional, Tuple


class TTLCache:
    def __init__(self, max_entries: int = 384):
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._max_entries = max_entries

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item:
            return None
        expires_at, value = item
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int = 1200) -> None:
        if len(self._store) >= self._max_entries:
            oldest_key = min(self._store.items(), key=lambda kv: kv[1][0])[0]
            self._store.pop(oldest_key, None)
        self._store[key] = (time.monotonic() + ttl_seconds, value)

    def clear(self) -> None:
        self._store.clear()

    def stats(self) -> dict:
        now = time.monotonic()
        active = sum(1 for exp, _ in self._store.values() if exp > now)
        return {"active_cached_feeds": active, "capacity": self._max_entries}


job_cache = TTLCache(max_entries=384)
