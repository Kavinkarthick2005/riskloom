import json
from typing import Any, Optional
import redis.asyncio as redis
from app.core.config import settings

class RedisCache:
    """
    Async Redis cache for market data with JSON serialization.
    """
    def __init__(self, url: str = settings.REDIS_URL):
        self._redis = redis.from_url(url, decode_responses=True)

    async def get(self, key: str) -> Optional[Any]:
        """Fetch and deserialize value from Redis."""
        try:
            value = await self._redis.get(key)
            if value:
                return json.loads(value)
        except Exception:
            return None
        return None

    async def set(self, key: str, value: Any, ttl_seconds: int):
        """Serialize and store value in Redis with TTL."""
        try:
            await self._redis.set(key, json.dumps(value), ex=ttl_seconds)
        except Exception:
            pass

    async def delete(self, key: str):
        """Remove a key from Redis."""
        try:
            await self._redis.delete(key)
        except Exception:
            pass

# Initialize a singleton instance
market_cache = RedisCache()
