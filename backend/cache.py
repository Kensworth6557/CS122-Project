"""Small in-memory cache with expiry.

Free API plans have tight limits (Marketaux: 100 requests a day), so every
upstream call goes through here. Concurrent requests for the same key share one
upstream call, which matters because the browser often asks for the same data
twice at once (React's development mode mounts components twice).
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

T = TypeVar("T")

MAX_ENTRIES = 1000

_entries: dict[str, tuple[float, Any]] = {}
_locks: dict[str, asyncio.Lock] = {}


def clear() -> None:
    _entries.clear()
    _locks.clear()


def _trim() -> None:
    now = time.monotonic()

    for key in [k for k, (expires, _) in _entries.items() if expires <= now]:
        del _entries[key]

    # Still too big: drop the entries closest to expiring.
    for key in sorted(_entries, key=lambda k: _entries[k][0])[
        : max(0, len(_entries) - MAX_ENTRIES)
    ]:
        del _entries[key]

    for key in [k for k, lock in _locks.items() if k not in _entries and not lock.locked()]:
        del _locks[key]


async def cached(
    key: str,
    ttl_seconds: float,
    factory: Callable[[], Awaitable[T]],
) -> T:
    """Return the cached value for key, or await factory() and keep the result.

    Failures are not cached, so the next request tries again.
    """
    hit = _entries.get(key)

    if hit and hit[0] > time.monotonic():
        return hit[1]

    lock = _locks.setdefault(key, asyncio.Lock())

    async with lock:
        hit = _entries.get(key)

        if hit and hit[0] > time.monotonic():
            return hit[1]

        value = await factory()
        _entries[key] = (time.monotonic() + ttl_seconds, value)

        if len(_entries) > MAX_ENTRIES:
            _trim()

        return value
