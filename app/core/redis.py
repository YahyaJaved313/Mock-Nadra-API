"""Redis client and caching helpers."""

import json
from typing import Any

import redis.asyncio as aioredis

from app.config import settings

redis_client: aioredis.Redis | None = None


async def init_redis() -> aioredis.Redis:
    """Initialize Redis connection pool."""
    global redis_client
    redis_client = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    return redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


def get_redis() -> aioredis.Redis:
    """Get the Redis client instance."""
    if redis_client is None:
        raise RuntimeError("Redis not initialized. Call init_redis() first.")
    return redis_client


async def get_cached(key: str) -> Any | None:
    """Get a cached value by key."""
    r = get_redis()
    value = await r.get(key)
    if value:
        return json.loads(value)
    return None


async def set_cached(key: str, value: Any, ttl: int = 300) -> None:
    """Set a cached value with TTL in seconds (default 5 min)."""
    r = get_redis()
    await r.setex(key, ttl, json.dumps(value, default=str))


async def delete_cached(key: str) -> None:
    """Delete a cached key."""
    r = get_redis()
    await r.delete(key)


async def blacklist_token(jti: str, ttl: int) -> None:
    """Add a token JTI to the blacklist in Redis for the given TTL seconds."""
    r = get_redis()
    await r.setex(f"blacklist:{jti}", ttl, "1")


async def is_token_blacklisted(jti: str) -> bool:
    """Check if a token JTI is blacklisted."""
    r = get_redis()
    return await r.exists(f"blacklist:{jti}") > 0
