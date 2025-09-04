#!/usr/bin/env python3
"""
Cache Management
Provides caching functionality using Redis
"""

import json
import pickle
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Callable
from functools import wraps
import asyncio
import hashlib

try:
    import redis.asyncio as redis
    from redis.asyncio import Redis
except ImportError:
    import redis
    from redis import Redis

from app.core.config import settings
from app.core.logging import get_logger
from app.core.utils import json_utils

logger = get_logger(__name__)


class CacheManager:
    """Redis cache manager"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or settings.REDIS_URL
        self._redis: Optional[Redis] = None
        self.default_ttl = 3600  # 1 hour
        self.key_prefix = settings.CACHE_KEY_PREFIX or "saas_ai_whatsapp"
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self._redis = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            
            # Test connection
            await self._redis.ping()
            logger.info("Connected to Redis cache")
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            self._redis = None
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self._redis:
            await self._redis.close()
            self._redis = None
            logger.info("Disconnected from Redis cache")
    
    def _make_key(self, key: str) -> str:
        """Create prefixed cache key"""
        return f"{self.key_prefix}:{key}"
    
    def _serialize_value(self, value: Any) -> str:
        """Serialize value for storage"""
        if isinstance(value, (str, int, float, bool)):
            return json.dumps(value)
        elif isinstance(value, (dict, list, tuple)):
            return json.dumps(value, ensure_ascii=False)
        else:
            # Use pickle for complex objects
            import base64
            pickled = pickle.dumps(value)
            encoded = base64.b64encode(pickled).decode('utf-8')
            return f"pickle:{encoded}"
    
    def _deserialize_value(self, value: str) -> Any:
        """Deserialize value from storage"""
        if value.startswith("pickle:"):
            import base64
            encoded = value[7:]  # Remove 'pickle:' prefix
            pickled = base64.b64decode(encoded.encode('utf-8'))
            return pickle.loads(pickled)
        else:
            return json.loads(value)
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get value from cache"""
        if not self._redis:
            return default
        
        try:
            cache_key = self._make_key(key)
            value = await self._redis.get(cache_key)
            
            if value is None:
                return default
            
            return self._deserialize_value(value)
            
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {str(e)}")
            return default
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        nx: bool = False,
        xx: bool = False
    ) -> bool:
        """Set value in cache"""
        if not self._redis:
            return False
        
        try:
            cache_key = self._make_key(key)
            serialized_value = self._serialize_value(value)
            ttl = ttl or self.default_ttl
            
            result = await self._redis.set(
                cache_key,
                serialized_value,
                ex=ttl,
                nx=nx,
                xx=xx
            )
            
            return bool(result)
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self._redis:
            return False
        
        try:
            cache_key = self._make_key(key)
            result = await self._redis.delete(cache_key)
            return bool(result)
            
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {str(e)}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        if not self._redis:
            return False
        
        try:
            cache_key = self._make_key(key)
            result = await self._redis.exists(cache_key)
            return bool(result)
            
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {str(e)}")
            return False
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration for key"""
        if not self._redis:
            return False
        
        try:
            cache_key = self._make_key(key)
            result = await self._redis.expire(cache_key, ttl)
            return bool(result)
            
        except Exception as e:
            logger.error(f"Cache expire error for key {key}: {str(e)}")
            return False
    
    async def ttl(self, key: str) -> int:
        """Get time to live for key"""
        if not self._redis:
            return -1
        
        try:
            cache_key = self._make_key(key)
            return await self._redis.ttl(cache_key)
            
        except Exception as e:
            logger.error(f"Cache TTL error for key {key}: {str(e)}")
            return -1
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment numeric value"""
        if not self._redis:
            return None
        
        try:
            cache_key = self._make_key(key)
            return await self._redis.incrby(cache_key, amount)
            
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {str(e)}")
            return None
    
    async def decrement(self, key: str, amount: int = 1) -> Optional[int]:
        """Decrement numeric value"""
        if not self._redis:
            return None
        
        try:
            cache_key = self._make_key(key)
            return await self._redis.decrby(cache_key, amount)
            
        except Exception as e:
            logger.error(f"Cache decrement error for key {key}: {str(e)}")
            return None
    
    async def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values from cache"""
        if not self._redis or not keys:
            return {}
        
        try:
            cache_keys = [self._make_key(key) for key in keys]
            values = await self._redis.mget(cache_keys)
            
            result = {}
            for i, key in enumerate(keys):
                if values[i] is not None:
                    result[key] = self._deserialize_value(values[i])
            
            return result
            
        except Exception as e:
            logger.error(f"Cache get_many error: {str(e)}")
            return {}
    
    async def set_many(
        self,
        mapping: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Set multiple values in cache"""
        if not self._redis or not mapping:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            
            # Use pipeline for efficiency
            pipe = self._redis.pipeline()
            
            for key, value in mapping.items():
                cache_key = self._make_key(key)
                serialized_value = self._serialize_value(value)
                pipe.set(cache_key, serialized_value, ex=ttl)
            
            await pipe.execute()
            return True
            
        except Exception as e:
            logger.error(f"Cache set_many error: {str(e)}")
            return False
    
    async def delete_many(self, keys: List[str]) -> int:
        """Delete multiple keys from cache"""
        if not self._redis or not keys:
            return 0
        
        try:
            cache_keys = [self._make_key(key) for key in keys]
            return await self._redis.delete(*cache_keys)
            
        except Exception as e:
            logger.error(f"Cache delete_many error: {str(e)}")
            return 0
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        if not self._redis:
            return 0
        
        try:
            cache_pattern = self._make_key(pattern)
            keys = await self._redis.keys(cache_pattern)
            
            if keys:
                return await self._redis.delete(*keys)
            
            return 0
            
        except Exception as e:
            logger.error(f"Cache clear_pattern error: {str(e)}")
            return 0
    
    async def flush_all(self) -> bool:
        """Flush all cache data"""
        if not self._redis:
            return False
        
        try:
            await self._redis.flushdb()
            return True
            
        except Exception as e:
            logger.error(f"Cache flush_all error: {str(e)}")
            return False
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        if not self._redis:
            return {}
        
        try:
            info = await self._redis.info()
            return {
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory", 0),
                "used_memory_human": info.get("used_memory_human", "0B"),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "uptime_in_seconds": info.get("uptime_in_seconds", 0)
            }
            
        except Exception as e:
            logger.error(f"Cache stats error: {str(e)}")
            return {}


class SessionCache:
    """Session-specific cache manager"""
    
    def __init__(self, cache_manager: CacheManager, session_id: str):
        self.cache_manager = cache_manager
        self.session_id = session_id
        self.session_prefix = f"session:{session_id}"
    
    def _make_session_key(self, key: str) -> str:
        """Create session-specific key"""
        return f"{self.session_prefix}:{key}"
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get value from session cache"""
        session_key = self._make_session_key(key)
        return await self.cache_manager.get(session_key, default)
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in session cache"""
        session_key = self._make_session_key(key)
        return await self.cache_manager.set(session_key, value, ttl)
    
    async def delete(self, key: str) -> bool:
        """Delete key from session cache"""
        session_key = self._make_session_key(key)
        return await self.cache_manager.delete(session_key)
    
    async def clear_session(self) -> int:
        """Clear all session data"""
        pattern = f"{self.session_prefix}:*"
        return await self.cache_manager.clear_pattern(pattern)


class RateLimitCache:
    """Rate limiting cache manager"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
    
    async def is_rate_limited(
        self,
        identifier: str,
        limit: int,
        window: int,
        key_prefix: str = "rate_limit"
    ) -> tuple[bool, Dict[str, Any]]:
        """Check if identifier is rate limited"""
        key = f"{key_prefix}:{identifier}"
        
        current_count = await self.cache_manager.get(key, 0)
        
        if current_count >= limit:
            ttl = await self.cache_manager.ttl(key)
            return True, {
                "limited": True,
                "limit": limit,
                "remaining": 0,
                "reset_time": datetime.utcnow() + timedelta(seconds=ttl)
            }
        
        # Increment counter
        new_count = await self.cache_manager.increment(key)
        
        if new_count == 1:
            # Set expiration for new key
            await self.cache_manager.expire(key, window)
        
        ttl = await self.cache_manager.ttl(key)
        
        return False, {
            "limited": False,
            "limit": limit,
            "remaining": limit - new_count,
            "reset_time": datetime.utcnow() + timedelta(seconds=ttl)
        }


# Cache decorators
def cached(
    ttl: int = 3600,
    key_func: Optional[Callable] = None,
    cache_manager: Optional[CacheManager] = None
):
    """Decorator to cache function results"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            nonlocal cache_manager
            if cache_manager is None:
                cache_manager = get_cache_manager()
            
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Default key generation
                key_parts = [func.__name__]
                key_parts.extend(str(arg) for arg in args)
                key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
                cache_key = hashlib.md5(":".join(key_parts).encode()).hexdigest()
            
            # Try to get from cache
            cached_result = await cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            
            await cache_manager.set(cache_key, result, ttl)
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, we need to run in event loop
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(async_wrapper(*args, **kwargs))
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def cache_invalidate(pattern: str, cache_manager: Optional[CacheManager] = None):
    """Decorator to invalidate cache patterns after function execution"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            nonlocal cache_manager
            if cache_manager is None:
                cache_manager = get_cache_manager()
            
            # Execute function
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            
            # Invalidate cache
            await cache_manager.clear_pattern(pattern)
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(async_wrapper(*args, **kwargs))
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Global cache manager instance
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """Get global cache manager instance"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


async def init_cache():
    """Initialize cache connection"""
    cache_manager = get_cache_manager()
    await cache_manager.connect()


async def close_cache():
    """Close cache connection"""
    cache_manager = get_cache_manager()
    await cache_manager.disconnect()


# Cache key generators
class CacheKeys:
    """Cache key generators for different data types"""
    
    @staticmethod
    def user(user_id: int) -> str:
        return f"user:{user_id}"
    
    @staticmethod
    def user_profile(user_id: int) -> str:
        return f"user_profile:{user_id}"
    
    @staticmethod
    def user_subscription(user_id: int) -> str:
        return f"user_subscription:{user_id}"
    
    @staticmethod
    def conversation(conversation_id: int) -> str:
        return f"conversation:{conversation_id}"
    
    @staticmethod
    def user_conversations(user_id: int) -> str:
        return f"user_conversations:{user_id}"
    
    @staticmethod
    def whatsapp_connection(user_id: int) -> str:
        return f"whatsapp_connection:{user_id}"
    
    @staticmethod
    def ai_model_config(model_name: str) -> str:
        return f"ai_model_config:{model_name}"
    
    @staticmethod
    def knowledge_base(kb_id: int) -> str:
        return f"knowledge_base:{kb_id}"
    
    @staticmethod
    def file_metadata(file_id: int) -> str:
        return f"file_metadata:{file_id}"
    
    @staticmethod
    def usage_stats(user_id: int, date: str) -> str:
        return f"usage_stats:{user_id}:{date}"
    
    @staticmethod
    def rate_limit(identifier: str, endpoint: str) -> str:
        return f"rate_limit:{endpoint}:{identifier}"
    
    @staticmethod
    def session(session_id: str) -> str:
        return f"session:{session_id}"
    
    @staticmethod
    def api_response(endpoint: str, params_hash: str) -> str:
        return f"api_response:{endpoint}:{params_hash}"


# Utility functions
async def cache_user_data(user_id: int, user_data: Dict[str, Any], ttl: int = 3600):
    """Cache user data"""
    cache_manager = get_cache_manager()
    key = CacheKeys.user(user_id)
    await cache_manager.set(key, user_data, ttl)


async def get_cached_user_data(user_id: int) -> Optional[Dict[str, Any]]:
    """Get cached user data"""
    cache_manager = get_cache_manager()
    key = CacheKeys.user(user_id)
    return await cache_manager.get(key)


async def invalidate_user_cache(user_id: int):
    """Invalidate all user-related cache"""
    cache_manager = get_cache_manager()
    patterns = [
        f"user:{user_id}*",
        f"user_profile:{user_id}*",
        f"user_conversations:{user_id}*",
        f"user_subscription:{user_id}*",
        f"whatsapp_connection:{user_id}*",
        f"usage_stats:{user_id}*"
    ]
    
    for pattern in patterns:
        await cache_manager.clear_pattern(pattern)


# Export main classes and functions
__all__ = [
    "CacheManager",
    "SessionCache",
    "RateLimitCache",
    "cached",
    "cache_invalidate",
    "get_cache_manager",
    "init_cache",
    "close_cache",
    "CacheKeys",
    "cache_user_data",
    "get_cached_user_data",
    "invalidate_user_cache"
]