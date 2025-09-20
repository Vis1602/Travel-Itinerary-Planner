import time
from collections import deque
from typing import Dict


class RateLimiter:
    def __init__(self, max_per_minute: int):
        self.max_per_minute = max_per_minute
        self.calls: deque[float] = deque()

    def acquire(self) -> None:
        now = time.time()
        while self.calls and now - self.calls[0] > 60:
            self.calls.popleft()
        if len(self.calls) >= self.max_per_minute:
            sleep_time = 60 - (now - self.calls[0])
            time.sleep(max(sleep_time, 0))
        self.calls.append(time.time())


class MemoryCache:
    def __init__(self):
        self.store: Dict[str, tuple[float, dict]] = {}

    def get(self, key: str):
        v = self.store.get(key)
        if not v:
            return None
        expires, data = v
        if time.time() > expires:
            del self.store[key]
            return None
        return data

    def set(self, key: str, data: dict, ttl_seconds: int):
        self.store[key] = (time.time() + ttl_seconds, data)


