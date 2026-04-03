from redis.asyncio import Redis, ConnectionPool
from typing import Optional
from src.core.config import settings

_pool: Optional[ConnectionPool] = None
_redis: Optional[Redis] = None


def get_redis_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            settings.redis_url,
            password=settings.redis_password,
            decode_responses=True,
            max_connections=20,
        )
    return _pool


async def get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis(connection_pool=get_redis_pool())
    return _redis


async def close_redis() -> None:
    global _redis, _pool
    if _redis is not None:
        await _redis.aclose()
        _redis = None
    if _pool is not None:
        await _pool.aclose()
        _pool = None
