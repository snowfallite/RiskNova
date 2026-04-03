import json
from typing import Any, Callable, Optional
from redis.asyncio import Redis
from src.core.redis_client import get_redis


class CacheService:
    """Redis-backed cache with get/set/delete/pattern-delete operations."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def get(self, key: str) -> Optional[str]:
        return await self._redis.get(key)

    async def get_json(self, key: str) -> Optional[Any]:
        raw = await self._redis.get(key)
        if raw is None:
            return None
        return json.loads(raw)

    async def set(self, key: str, value: str, ttl: int) -> None:
        await self._redis.setex(key, ttl, value)

    async def set_json(self, key: str, value: Any, ttl: int) -> None:
        await self._redis.setex(key, ttl, json.dumps(value, ensure_ascii=False, default=str))

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a glob pattern. Returns count deleted."""
        keys = await self._redis.keys(pattern)
        if keys:
            return await self._redis.delete(*keys)
        return 0

    async def get_ttl(self, key: str) -> int:
        """Returns remaining TTL in seconds, -1 if no TTL, -2 if not exists."""
        return await self._redis.ttl(key)

    async def exists(self, key: str) -> bool:
        return bool(await self._redis.exists(key))

    async def get_or_fetch(
        self,
        key: str,
        fetcher: Callable,
        ttl: int,
    ) -> Any:
        """
        Cache-aside pattern: try cache first, on miss call fetcher(), cache result.
        fetcher must be an async callable returning a JSON-serializable value.
        """
        cached = await self.get_json(key)
        if cached is not None:
            return cached
        value = await fetcher()
        if value is not None:
            await self.set_json(key, value, ttl)
        return value


async def get_cache_service() -> CacheService:
    redis = await get_redis()
    return CacheService(redis)
