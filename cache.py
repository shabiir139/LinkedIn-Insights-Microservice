"""
Caching service using Redis
Provides TTL-based caching for API responses
"""
import json
import logging
from typing import Optional, Any
import redis.asyncio as redis
from config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Redis-based caching service with TTL support
    """
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.ttl = settings.cache_ttl
    
    async def connect(self):
        """Establish connection to Redis"""
        try:
            self.redis_client = await redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Successfully connected to Redis")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    async def close(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Redis connection closed")
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        if not self.redis_client:
            return None
        
        try:
            value = await self.redis_client.get(key)
            if value:
                logger.debug(f"Cache hit for key: {key}")
                return json.loads(value)
            logger.debug(f"Cache miss for key: {key}")
            return None
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default: from config)
        """
        if not self.redis_client:
            return
        
        try:
            ttl = ttl or self.ttl
            serialized = json.dumps(value, default=str)
            await self.redis_client.setex(key, ttl, serialized)
            logger.debug(f"Cached value for key: {key} with TTL: {ttl}s")
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
    
    async def delete(self, key: str):
        """
        Delete value from cache
        
        Args:
            key: Cache key to delete
        """
        if not self.redis_client:
            return
        
        try:
            await self.redis_client.delete(key)
            logger.debug(f"Deleted cache key: {key}")
        except Exception as e:
            logger.error(f"Error deleting from cache: {e}")
    
    async def clear_pattern(self, pattern: str):
        """
        Clear all keys matching pattern
        
        Args:
            pattern: Pattern to match (e.g., "page:*")
        """
        if not self.redis_client:
            return
        
        try:
            keys = await self.redis_client.keys(pattern)
            if keys:
                await self.redis_client.delete(*keys)
                logger.info(f"Cleared {len(keys)} keys matching pattern: {pattern}")
        except Exception as e:
            logger.error(f"Error clearing pattern from cache: {e}")


# Global cache instance
cache_service = CacheService()
