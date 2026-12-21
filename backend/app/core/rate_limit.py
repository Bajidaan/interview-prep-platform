"""Slows down password guessing and mass sign-ups."""

import math
import time
from collections import deque

from fastapi import Request

from app.core.config import settings
from app.core.exceptions import RateLimitError


class RateLimit:
    """Route dependency that allows each IP address `times` requests per `seconds`.

    Counts are kept in memory. That is enough while the backend runs as one process;
    with more, each would count separately.
    """

    def __init__(self, times: int, seconds: int):
        self.times = times
        self.seconds = seconds
        self.requests: dict[str, deque[float]] = {}
        self.next_cleanup = 0.0

    async def __call__(self, request: Request) -> None:
        """Count the request, or raise RateLimitError."""
        if not settings.RATE_LIMIT_ENABLED:
            return
        now = time.monotonic()
        self._forget_old(now)
        address = request.client.host if request.client else "unknown"
        recent = self.requests.setdefault(address, deque())
        while recent and recent[0] <= now - self.seconds:
            recent.popleft()
        if len(recent) >= self.times:
            wait = max(1, math.ceil(recent[0] + self.seconds - now))
            minutes = math.ceil(wait / 60)
            when = "in a minute" if minutes == 1 else f"in {minutes} minutes"
            raise RateLimitError(wait, f"Too many attempts. Please try again {when}.")
        recent.append(now)

    def _forget_old(self, now: float) -> None:
        """Drop addresses that have been quiet, so memory use can't keep growing."""
        if now < self.next_cleanup:
            return
        self.next_cleanup = now + self.seconds
        limit = now - self.seconds
        self.requests = {a: r for a, r in self.requests.items() if r and r[-1] > limit}
