"""Per-address refusal counters for public client links (ACE-05 and issue #198).

Local mode keeps the existing process-local counter. Homologation shares the fixed
window through PostgreSQL and checks it before resolving the client link.
"""

import hmac
import logging
import math
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from ipaddress import IPv4Address, IPv6Address, ip_address

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import IPvAnyNetwork
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access.contracts import InvalidClientLinkError
from lastro.api.problems import problem
from lastro.core.db import Database

logger = logging.getLogger(__name__)

TOO_MANY_TITLE = "Muitas tentativas"
TOO_MANY_DETAIL = (
    "Acesso pausado por 15 minutos depois de muitas tentativas. "
    "Espere e tente de novo, ou peça um novo link ao seu contador."
)

_ACTIVE_PAUSE = text("""
    SELECT expires_at FROM public.public_link_refusals
    WHERE client_key = :client_key AND expires_at > :now AND refusal_count >= :max_refusals
""")
_COUNT_REFUSAL = text("""
    INSERT INTO public.public_link_refusals AS counter (client_key, expires_at, refusal_count)
    VALUES (:client_key, :expires_at, 1)
    ON CONFLICT (client_key) DO UPDATE SET
        expires_at = CASE WHEN counter.expires_at <= :now
                         THEN EXCLUDED.expires_at ELSE counter.expires_at END,
        refusal_count = CASE WHEN counter.expires_at <= :now
                            THEN 1 ELSE counter.refusal_count + 1 END
""")
_DELETE_EXPIRED = text("""
    WITH expired AS (
        SELECT client_key FROM public.public_link_refusals
        WHERE expires_at <= :now
        ORDER BY expires_at
        LIMIT 100 FOR UPDATE SKIP LOCKED
    )
    DELETE FROM public.public_link_refusals AS counter
    USING expired WHERE counter.client_key = expired.client_key
""")


WINDOW = timedelta(minutes=15)
SWEEP_EVERY = timedelta(minutes=1)
MAX_TRACKED_IPS = 10_000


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
        self._last_sweep: datetime | None = None

    def seconds_paused(self, ip: str, now: datetime) -> int | None:
        """Seconds until the IP may try again, or None when it is not paused.

        Args:
            ip: address of the caller.
            now: the app clock.
        """
        self._forget_old(now)
        found = self._refusals.get(ip)
        if found is None:
            return None
        started, count = found
        # Between two sweeps the window of the IP may be over: checked here, not by the sweep.
        if count < self._max_refusals or now >= started + self._window:
            return None
        return max(1, math.ceil((started + self._window - now).total_seconds()))

    def register_refusal(self, ip: str, now: datetime) -> None:
        """Count one refused link for the IP; the first one opens its window.

        A new IP is not counted while `MAX_TRACKED_IPS` IPs are held (plan D12).

        Args:
            ip: address of the caller.
            now: the app clock.
        """
        self._forget_old(now)
        found = self._refusals.get(ip)
        if found is None and len(self._refusals) >= MAX_TRACKED_IPS:
            return
        started, count = found or (now, 0)
        if now >= started + self._window:  # its window ended between two sweeps
            started, count = now, 0
        self._refusals[ip] = (started, count + 1)

    def _forget_old(self, now: datetime) -> None:
        """Drop the IPs whose window is over, at most once every `SWEEP_EVERY`."""
        if self._last_sweep is not None and now - self._last_sweep < SWEEP_EVERY:
            return
        self._last_sweep = now
        self._refusals = {
            ip: (started, count)
            for ip, (started, count) in self._refusals.items()
            if now < started + self._window
        }


def client_ip(request: Request, trusted_proxies: tuple[IPvAnyNetwork, ...]) -> str:
    """Return the peer address unless a trusted proxy supplied a single valid client IP."""
    peer = request.client.host if request.client else ""
    address = _canonical_address(peer)
    if address is None:
        return peer
    if any(address in network for network in trusted_proxies):
        forwarded = request.headers.getlist("fly-client-ip")
        if len(forwarded) == 1:
            client = _canonical_address(forwarded[0])
            if client is not None:
                return str(client)
    return str(address)


def _canonical_address(value: str) -> IPv4Address | IPv6Address | None:
    if "%" in value:
        return None
    try:
        address = ip_address(value)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


class PostgresPublicLinkLimiter:
    """Persist refused attempts separately from the link lookup transaction."""

    def __init__(self, database: Database, max_refusals: int, key: bytes) -> None:
        self._database = database
        self._max_refusals = max_refusals
        self._key = key

    def _client_key(self, ip: str) -> bytes:
        return hmac.digest(self._key, ip.encode(), "sha256")

    async def seconds_paused(self, ip: str, now: datetime) -> int | None:
        """Return the remaining seconds if this address reached its limit."""
        async with self._database.engine.connect() as connection:
            expires_at = await connection.scalar(
                _ACTIVE_PAUSE, {
                    "client_key": self._client_key(ip),
                    "now": now,
                    "max_refusals": self._max_refusals,
                },
            )
        if expires_at is None:
            return None
        # A replica's clock can lag the one that started the shared window.
        remaining = min(expires_at - now, WINDOW)
        return max(1, math.ceil(remaining.total_seconds()))

    async def register_refusal(self, ip: str, now: datetime) -> None:
        """Increment a window atomically and remove a bounded batch of expired entries."""
        async with self._database.engine.begin() as connection:
            await connection.execute(
                _COUNT_REFUSAL, {
                    "client_key": self._client_key(ip), "now": now, "expires_at": now + WINDOW,
                },
            )
            await connection.execute(_DELETE_EXPIRED, {"now": now})


def _counter_unavailable(error: BaseException) -> JSONResponse:
    logger.warning("public link counter is unavailable (%s)", type(error).__name__)
    return problem(
        503,
        "Não foi possível abrir o link",
        "A verificação das tentativas está temporariamente indisponível. "
        "Tente abrir o link de novo em alguns minutos.",
    )


async def resolve_limited_link[Link](
    request: Request,
    db: AsyncSession,
    now: datetime,
    resolve: Callable[[], Awaitable[Link]],
) -> Link | JSONResponse:
    """Check the shared policy before any public route resolves a client link."""
    limiter = request.app.state.link_limiter
    caller = client_ip(request, request.app.state.settings.trusted_link_proxies)
    hosted = isinstance(limiter, PostgresPublicLinkLimiter)
    try:
        wait = (
            await limiter.seconds_paused(caller, now) if hosted else limiter.seconds_paused(caller, now)
        )
    except (SQLAlchemyError, OSError) as error:
        return _counter_unavailable(error)
    if wait is not None:
        response = problem(429, TOO_MANY_TITLE, TOO_MANY_DETAIL)
        response.headers["Retry-After"] = str(wait)
        return response

    try:
        return await resolve()
    except InvalidClientLinkError:
        if hosted:
            try:
                # Release the lookup connection before acquiring one for the independent write.
                await db.rollback()
                await limiter.register_refusal(caller, now)
            except (SQLAlchemyError, OSError) as error:
                return _counter_unavailable(error)
        else:
            limiter.register_refusal(caller, now)
        raise
