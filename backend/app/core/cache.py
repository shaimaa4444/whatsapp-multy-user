#!/usr/bin/env python3
"""
Advanced caching system for performance optimization.
"""

import json
import pickle
import hashlib
from typing import Any, Optional, Dict, List, Union, Callable
from datetime import datetime, timedelta
from functools import wraps
import asyncio
import redis.asyncio as redis
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheManager:
    """Advanced cache manager with multiple backends and strategies."""
    
    def __init__(self):
        self.redis_client: Optional[Redis] = None
        self.local_cache: Dict[str, Dict] = {}
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'errors': 0
        }
        self.default_ttl = 3600  # 1 hour
        self.key_prefix = settings.CACHE_KEY_PREFIX or "saas_ai_whatsapp"
    
    async def initialize(self):
        """Initialize cache connections."""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )
            
            # Test connection
            await self.redis_client.ping()
            logger.info("Redis cache initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis cache: {e}")
            self.redis_client = None
    
    async def close(self):
        """Close cache connections."""
        if self.redis_client:
            await self.redis_client.close()
    
    def _make_key(self, key: str) -> str:
        """Create prefixed cache key"""
        return f"{self.key_prefix}:{key}"
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate cache key from arguments."""
        key_data = f"{prefix}:{args}:{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _serialize_value(self, value: Any) -> str:
        """Serialize value for caching."""
        if isinstance(value, (str, int, float, bool)):
            return json.dumps(value)
        else:
            return pickle.dumps(value).hex()
    
    def _deserialize_value(self, value: str) -> Any:
        """Deserialize cached value."""
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError):
            try:
                return pickle.loads(bytes.fromhex(value))
            except Exception:
                return value
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get value from cache."""
        try:
            # Try Redis first
            if self.redis_client:
                value = await self.redis_client.get(key)
                if value is not None:
                    self.cache_stats['hits'] += 1
                    return self._deserialize_value(value)
            
            # Try local cache
            if key in self.local_cache:
                cache_entry = self.local_cache[key]
                if cache_entry['expires_at'] > datetime.utcnow():
                    self.cache_stats['hits'] += 1
                    return cache_entry['value']
                else:
                    del self.local_cache[key]
            
            self.cache_stats['misses'] += 1
            return default
            
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return default
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        nx: bool = False,
        xx: bool = False
    ) -> bool:
        """Set value in cache."""
        try:
            serialized_value = self._serialize_value(value)
            ttl = ttl or self.default_ttl
            
            # Set in Redis
            if self.redis_client:
                cache_key = self._make_key(key)
                result = await self.redis_client.set(
                    cache_key,
                    serialized_value,
                    ex=ttl,
                    nx=nx,
                    xx=xx
                )
                if not result:
                    return False
            
            # Set in local cache
            self.local_cache[key] = {
                'value': value,
                'expires_at': datetime.utcnow() + timedelta(seconds=ttl)
            }
            
            self.cache_stats['sets'] += 1
            return True
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            deleted = False
            
            # Delete from Redis
            if self.redis_client:
                cache_key = self._make_key(key)
                result = await self.redis_client.delete(cache_key)
                deleted = bool(result)
            
            # Delete from local cache
            if key in self.local_cache:
                del self.local_cache[key]
                deleted = True
            
            if deleted:
                self.cache_stats['deletes'] += 1
            
            return deleted
            
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            # Check Redis first
            if self.redis_client:
                cache_key = self._make_key(key)
                result = await self.redis_client.exists(cache_key)
                if result:
                    return True
            
            # Check local cache
            if key in self.local_cache:
                cache_entry = self.local_cache[key]
                if cache_entry['expires_at'] > datetime.utcnow():
                    return True
                else:
                    del self.local_cache[key]
            
            return False
            
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration for key."""
        try:
            updated = False
            
            # Update Redis expiration
            if self.redis_client:
                cache_key = self._make_key(key)
                result = await self.redis_client.expire(cache_key, ttl)
                updated = bool(result)
            
            # Update local cache expiration
            if key in self.local_cache:
                self.local_cache[key]['expires_at'] = datetime.utcnow() + timedelta(seconds=ttl)
                updated = True
            
            return updated
            
        except Exception as e:
            logger.error(f"Cache expire error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def ttl(self, key: str) -> int:
        """Get time to live for key."""
        try:
            # Check Redis first
            if self.redis_client:
                cache_key = self._make_key(key)
                return await self.redis_client.ttl(cache_key)
            
            # Check local cache
            if key in self.local_cache:
                cache_entry = self.local_cache[key]
                remaining = cache_entry['expires_at'] - datetime.utcnow()
                return max(0, int(remaining.total_seconds()))
            
            return -1
            
        except Exception as e:
            logger.error(f"Cache TTL error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return -1
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment numeric value."""
        try:
            # Use Redis for atomic increment
            if self.redis_client:
                cache_key = self._make_key(key)
                return await self.redis_client.incrby(cache_key, amount)
            
            # Fallback to local cache (not atomic)
            current_value = await self.get(key, 0)
            if isinstance(current_value, (int, float)):
                new_value = int(current_value) + amount
                await self.set(key, new_value)
                return new_value
            
            return None
            
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return None
    
    async def decrement(self, key: str, amount: int = 1) -> Optional[int]:
        """Decrement numeric value."""
        try:
            # Use Redis for atomic decrement
            if self.redis_client:
                cache_key = self._make_key(key)
                return await self.redis_client.decrby(cache_key, amount)
            
            # Fallback to local cache (not atomic)
            current_value = await self.get(key, 0)
            if isinstance(current_value, (int, float)):
                new_value = int(current_value) - amount
                await self.set(key, new_value)
                return new_value
            
            return None
            
        except Exception as e:
            logger.error(f"Cache decrement error for key {key}: {e}")
            self.cache_stats['errors'] += 1
            return None
    
    async def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values from cache."""
        if not keys:
            return {}
        
        try:
            result = {}
            
            # Get from Redis first
            if self.redis_client:
                cache_keys = [self._make_key(key) for key in keys]
                values = await self.redis_client.mget(cache_keys)
                
                for i, key in enumerate(keys):
                    if values[i] is not None:
                        result[key] = self._deserialize_value(values[i])
            
            # Get remaining from local cache
            for key in keys:
                if key not in result and key in self.local_cache:
                    cache_entry = self.local_cache[key]
                    if cache_entry['expires_at'] > datetime.utcnow():
                        result[key] = cache_entry['value']
                    else:
                        del self.local_cache[key]
            
            return result
            
        except Exception as e:
            logger.error(f"Cache get_many error: {e}")
            self.cache_stats['errors'] += 1
            return {}
    
    async def set_many(
        self,
        mapping: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Set multiple values in cache."""
        if not mapping:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            expires_at = datetime.utcnow() + timedelta(seconds=ttl)
            
            # Set in Redis using pipeline
            if self.redis_client:
                pipe = self.redis_client.pipeline()
                
                for key, value in mapping.items():
                    cache_key = self._make_key(key)
                    serialized_value = self._serialize_value(value)
                    pipe.set(cache_key, serialized_value, ex=ttl)
                
                await pipe.execute()
            
            # Set in local cache
            for key, value in mapping.items():
                self.local_cache[key] = {
                    'value': value,
                    'expires_at': expires_at
                }
            
            self.cache_stats['sets'] += len(mapping)
            return True
            
        except Exception as e:
            logger.error(f"Cache set_many error: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def delete_many(self, keys: List[str]) -> int:
        """Delete multiple keys from cache."""
        if not keys:
            return 0
        
        try:
            deleted_count = 0
            
            # Delete from Redis
            if self.redis_client:
                cache_keys = [self._make_key(key) for key in keys]
                deleted_count = await self.redis_client.delete(*cache_keys)
            
            # Delete from local cache
            local_deleted = 0
            for key in keys:
                if key in self.local_cache:
                    del self.local_cache[key]
                    local_deleted += 1
            
            # Return max of Redis and local deletions
            total_deleted = max(deleted_count, local_deleted)
            if total_deleted > 0:
                self.cache_stats['deletes'] += total_deleted
            
            return total_deleted
            
        except Exception as e:
            logger.error(f"Cache delete_many error: {e}")
            self.cache_stats['errors'] += 1
            return 0
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern."""
        try:
            deleted_count = 0
            
            # Clear from Redis
            if self.redis_client:
                cache_pattern = self._make_key(pattern)
                keys = await self.redis_client.keys(cache_pattern)
                
                if keys:
                    deleted_count = await self.redis_client.delete(*keys)
            
            # Clear from local cache
            import fnmatch
            local_keys_to_delete = []
            for key in self.local_cache.keys():
                if fnmatch.fnmatch(key, pattern):
                    local_keys_to_delete.append(key)
            
            for key in local_keys_to_delete:
                del self.local_cache[key]
            
            total_deleted = max(deleted_count, len(local_keys_to_delete))
            if total_deleted > 0:
                self.cache_stats['deletes'] += total_deleted
            
            return total_deleted
            
        except Exception as e:
            logger.error(f"Cache clear_pattern error: {e}")
            self.cache_stats['errors'] += 1
            return 0
    
    async def flush_all(self) -> bool:
        """Flush all cache data."""
        try:
            # Flush Redis
            if self.redis_client:
                await self.redis_client.flushdb()
            
            # Clear local cache
            self.local_cache.clear()
            
            # Reset stats
            self.cache_stats = {
                'hits': 0,
                'misses': 0,
                'sets': 0,
                'deletes': 0,
                'errors': 0
            }
            
            return True
            
        except Exception as e:
            logger.error(f"Cache flush_all error: {e}")
            self.cache_stats['errors'] += 1
            return False
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            stats = {
                "local_cache_size": len(self.local_cache),
                "cache_hits": self.cache_stats['hits'],
                "cache_misses": self.cache_stats['misses'],
                "cache_sets": self.cache_stats['sets'],
                "cache_deletes": self.cache_stats['deletes'],
                "cache_errors": self.cache_stats['errors'],
                "hit_rate": 0.0
            }
            
            # Calculate hit rate
            total_requests = stats['cache_hits'] + stats['cache_misses']
            if total_requests > 0:
                stats['hit_rate'] = stats['cache_hits'] / total_requests
            
            # Add Redis stats if available
            if self.redis_client:
                try:
                    info = await self.redis_client.info()
                    stats.update({
                        "redis_connected_clients": info.get("connected_clients", 0),
                        "redis_used_memory": info.get("used_memory", 0),
                        "redis_used_memory_human": info.get("used_memory_human", "0B"),
                        "redis_keyspace_hits": info.get("keyspace_hits", 0),
                        "redis_keyspace_misses": info.get("keyspace_misses", 0),
                        "redis_total_commands_processed": info.get("total_commands_processed", 0),
                        "redis_uptime_in_seconds": info.get("uptime_in_seconds", 0)
                    })
                except Exception:
                    stats["redis_status"] = "disconnected"
            else:
                stats["redis_status"] = "not_configured"
            
            return stats
            
        except Exception as e:
            logger.error(f"Cache stats error: {e}")
            return {"error": str(e)}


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
    await cache_manager.initialize()


async def close_cache():
    """Close cache connection"""
    cache_manager = get_cache_manager()
    await cache_manager.close()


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