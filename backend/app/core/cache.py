import asyncio
import time
from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, List, Optional, Tuple

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import logger


class ICacheService(ABC):
    """Abstract cache & lightweight pub/sub interface for revocation, lockouts, and SSE."""

    @abstractmethod
    async def get(self, key: str) -> Optional[str]:
        """Fetch a string value by key, or None if missing/expired."""
        pass

    @abstractmethod
    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        """Store a string value with optional TTL in seconds."""
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Remove a key if present."""
        pass

    @abstractmethod
    async def incr(self, key: str, ttl_seconds: Optional[int] = None) -> int:
        """Atomically increment an integer counter and set TTL on first creation."""
        pass

    @abstractmethod
    async def publish(self, channel: str, message: str) -> None:
        """Publish an event message to a pub/sub channel."""
        pass

    @abstractmethod
    async def subscribe(self, channel: str) -> AsyncIterator[str]:
        """Yield messages published to a channel."""
        pass


class InMemoryCacheService(ICacheService):
    """Thread/async-safe in-memory cache and pub/sub used for tests and Redis-free dev."""

    def __init__(self) -> None:
        self._store: Dict[str, Tuple[str, Optional[float]]] = {}
        self._subscribers: Dict[str, List[asyncio.Queue[str]]] = {}

    def _prune_if_expired(self, key: str) -> None:
        item = self._store.get(key)
        if item and item[1] is not None and time.monotonic() > item[1]:
            self._store.pop(key, None)

    async def get(self, key: str) -> Optional[str]:
        self._prune_if_expired(key)
        item = self._store.get(key)
        return item[0] if item else None

    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        expires_at = (time.monotonic() + ttl_seconds) if ttl_seconds else None
        self._store[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def incr(self, key: str, ttl_seconds: Optional[int] = None) -> int:
        self._prune_if_expired(key)
        current = int(self._store[key][0]) if key in self._store else 0
        new_val = current + 1
        expires_at = self._store[key][1] if key in self._store else (
            (time.monotonic() + ttl_seconds) if ttl_seconds else None
        )
        self._store[key] = (str(new_val), expires_at)
        return new_val

    async def publish(self, channel: str, message: str) -> None:
        for queue in self._subscribers.get(channel, []):
            await queue.put(message)

    async def subscribe(self, channel: str) -> AsyncIterator[str]:
        queue: asyncio.Queue[str] = asyncio.Queue()
        self._subscribers.setdefault(channel, []).append(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            subs = self._subscribers.get(channel, [])
            if queue in subs:
                subs.remove(queue)


class RedisCacheService(ICacheService):
    """
    Redis-backed cache (local Redis or Upstash TLS `rediss://`) with automatic
    circuit-breaker fallback to InMemoryCacheService and timed reconnect recovery.
    """

    def __init__(
        self,
        redis_url: str = settings.REDIS_URL,
        reconnect_cooldown_seconds: float = 30.0,
    ) -> None:
        self._redis_url = (redis_url or "").strip()
        self._fallback = InMemoryCacheService()
        self._client: Optional[aioredis.Redis] = None
        self._reconnect_cooldown = max(1.0, float(reconnect_cooldown_seconds))
        self._fallback_until: float = 0.0
        self._disabled = self._redis_url.lower() in ("", "memory", "none", "disabled")

    def _in_fallback(self) -> bool:
        if self._disabled:
            return True
        return time.monotonic() < self._fallback_until

    def _trip_fallback(self, exc: Exception) -> None:
        logger.warning(
            f"Redis unavailable ({exc}); using in-memory fallback for {self._reconnect_cooldown:.0f}s."
        )
        self._fallback_until = time.monotonic() + self._reconnect_cooldown
        self._client = None

    def _get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_keepalive=True,
                health_check_interval=30,
                socket_connect_timeout=5,
                retry_on_timeout=True,
            )
        return self._client

    async def get(self, key: str) -> Optional[str]:
        if self._in_fallback():
            return await self._fallback.get(key)
        try:
            return await self._get_client().get(key)
        except Exception as exc:
            self._trip_fallback(exc)
            return await self._fallback.get(key)

    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        if self._in_fallback():
            await self._fallback.set(key, value, ttl_seconds)
            return
        try:
            await self._get_client().set(key, value, ex=ttl_seconds)
        except Exception as exc:
            self._trip_fallback(exc)
            await self._fallback.set(key, value, ttl_seconds)

    async def delete(self, key: str) -> None:
        if self._in_fallback():
            await self._fallback.delete(key)
            return
        try:
            await self._get_client().delete(key)
        except Exception as exc:
            self._trip_fallback(exc)
            await self._fallback.delete(key)

    async def incr(self, key: str, ttl_seconds: Optional[int] = None) -> int:
        if self._in_fallback():
            return await self._fallback.incr(key, ttl_seconds)
        try:
            client = self._get_client()
            val = await client.incr(key)
            if val == 1 and ttl_seconds:
                await client.expire(key, ttl_seconds)
            return int(val)
        except Exception as exc:
            self._trip_fallback(exc)
            return await self._fallback.incr(key, ttl_seconds)

    async def publish(self, channel: str, message: str) -> None:
        if self._in_fallback():
            await self._fallback.publish(channel, message)
            return
        try:
            await self._get_client().publish(channel, message)
        except Exception as exc:
            self._trip_fallback(exc)
            await self._fallback.publish(channel, message)

    async def subscribe(self, channel: str) -> AsyncIterator[str]:
        if self._in_fallback():
            async for msg in self._fallback.subscribe(channel):
                yield msg
            return
        try:
            pubsub = self._get_client().pubsub()
            await pubsub.subscribe(channel)
            try:
                async for item in pubsub.listen():
                    if item.get("type") == "message":
                        yield str(item["data"])
            finally:
                await pubsub.unsubscribe(channel)
                await pubsub.close()
        except Exception as exc:
            self._trip_fallback(exc)
            async for msg in self._fallback.subscribe(channel):
                yield msg


_cache_instance: Optional[ICacheService] = None


def get_cache_service() -> ICacheService:
    """Return process-scoped cache service (Redis with timed circuit-breaker fallback)."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = RedisCacheService()
    return _cache_instance
