"""Redis cache utilities."""

from typing import Any
import json

import redis.asyncio as redis

from app.core.config import settings


class CacheClient:
    """Async Redis cache client."""

    def __init__(self) -> None:
        """Initialize cache client."""
        self.redis = redis.from_url(settings.REDIS_URL)

    async def get(self, key: str) -> Any | None:
        """Get value from cache."""
        value = await self.redis.get(key)
        if value:
            return json.loads(value)
        return None

    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set value in cache with TTL."""
        await self.redis.set(key, json.dumps(value), ex=ttl)

    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        await self.redis.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return bool(await self.redis.exists(key))

    async def close(self) -> None:
        """Close Redis connection."""
        await self.redis.close()


# Singleton instance
cache = CacheClient()
