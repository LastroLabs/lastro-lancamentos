"""Limit of refused attempts on the public client link route (plan ACE-05, D11, c11).

Counts only the refusals of a link (unknown, invalidated, expired, inactive client or no active
responsible) per IP, in a fixed window that starts at the first refusal. At the limit the route
answers 429 without touching the database, even for a valid code. Opening a valid link never
counts.

Limits, written in `docs/modulos/access.md`: the counters live in the memory of one process
(several workers or replicas multiply the limit; a restart clears it) and, behind a reverse
proxy, every client arrives with the IP of the proxy. `X-Forwarded-For` is not read until the
hosting is decided, because the client can forge it.
"""

import math
from datetime import datetime, timedelta

WINDOW = timedelta(minutes=15)


class PublicLinkLimiter:
    """Refusals per IP in a fixed window; the clock is always given by the caller."""

    def __init__(self, max_refusals: int, window: timedelta = WINDOW) -> None:
        """Create an empty limiter.

        Args:
            max_refusals: refusals of one IP in a window that pause it (`LASTRO_LINK_TENTATIVAS`).
            window: length of the window, counted from the first refusal of the IP.
        """
        self._max_refusals = max_refusals
        self._window = window
        self._refusals: dict[str, tuple[datetime, int]] = {}

    def seconds_paused(self, ip: str, now: datetime) -> int | None:
        """Seconds until the IP may try again, or None when it is not paused.

        Args:
            ip: address of the caller.
            now: the app clock.
        """
        self._forget_old(now)
        found = self._refusals.get(ip)
        if found is None or found[1] < self._max_refusals:
            return None
        remaining = found[0] + self._window - now
        return max(1, math.ceil(remaining.total_seconds()))

    def register_refusal(self, ip: str, now: datetime) -> None:
        """Count one refused link for the IP; the first one opens its window.

        Args:
            ip: address of the caller.
            now: the app clock.
        """
        self._forget_old(now)
        started, count = self._refusals.get(ip, (now, 0))
        self._refusals[ip] = (started, count + 1)

    def _forget_old(self, now: datetime) -> None:
        """Drop the IPs whose window is over, so the memory does not grow."""
        self._refusals = {
            ip: (started, count)
            for ip, (started, count) in self._refusals.items()
            if now < started + self._window
        }
