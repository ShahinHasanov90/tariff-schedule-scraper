"""Simple token-bucket rate limiter."""

from __future__ import annotations

import threading
import time


class RateLimiter:
    """Blocks until at least `1 / rate_per_sec` seconds have passed since the last call."""

    def __init__(self, rate_per_sec: float, clock: callable = time.monotonic, sleep: callable = time.sleep) -> None:
        if rate_per_sec <= 0:
            raise ValueError("rate_per_sec must be > 0")
        self._min_interval = 1.0 / rate_per_sec
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._last_call: float = 0.0

    def acquire(self) -> None:
        with self._lock:
            now = self._clock()
            delta = now - self._last_call
            if delta < self._min_interval:
                self._sleep(self._min_interval - delta)
            self._last_call = self._clock()
