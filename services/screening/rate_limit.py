import time
from collections import deque
from threading import Lock

WINDOW_SECONDS = 60.0


class RateLimiter:
    """At most `limit` requests in any 60 seconds, for this one process."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._times: deque[float] = deque()
        self._lock = Lock()

    def allow(self) -> bool:
        now = time.monotonic()
        with self._lock:
            while self._times and now - self._times[0] >= WINDOW_SECONDS:
                self._times.popleft()
            if len(self._times) >= self._limit:
                return False
            self._times.append(now)
            return True
