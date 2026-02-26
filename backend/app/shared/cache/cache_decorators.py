"""
Cache Decorators Module

Caching decorators for expensive queries and operations.
Supports Redis and in-memory caching backends.
"""
import functools
import hashlib
import json
from datetime import timedelta
from typing import Any, Callable, Dict, List, Optional, Union

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class CacheBackend:
    """Base cache backend interface."""

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        raise NotImplementedError

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        raise NotImplementedError

    def delete(self, key: str) -> bool:
        """Delete value from cache."""
        raise NotImplementedError

    def exists(self, key: str) -> bool:
        """Check if key exists."""
        raise NotImplementedError

    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern."""
        raise NotImplementedError


class InMemoryCache(CacheBackend):
    """In-memory cache implementation for development."""

    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        """
        Initialize in-memory cache.

        Args:
            max_size: Maximum number of items to store
            default_ttl: Default time-to-live in seconds
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, Dict[str, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        import time

        item = self._cache.get(key)
        if item is None:
            return None

        # Check expiration
        if item.get("expires_at") and time.time() > item["expires_at"]:
            del self._cache[key]
            return None

        return item.get("value")

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        import time

        # Enforce max size
        if len(self._cache) >= self.max_size:
            self._evict_oldest()

        ttl = ttl or self.default_ttl
        self._cache[key] = {
            "value": value,
            "created_at": time.time(),
            "expires_at": time.time() + ttl if ttl else None,
        }
        return True

    def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def exists(self, key: str) -> bool:
        """Check if key exists."""
        return self.get(key) is not None

    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern (simple glob support)."""
        import fnmatch

        keys_to_delete = [
            key for key in self._cache if fnmatch.fnmatch(key, pattern)
        ]

        for key in keys_to_delete:
            del self._cache[key]

        return len(keys_to_delete)

    def _evict_oldest(self) -> None:
        """Evict oldest items when cache is full."""
        if not self._cache:
            return

        # Remove 10% of oldest items
        items_to_remove = max(1, self.max_size // 10)
        sorted_items = sorted(
            self._cache.items(),
            key=lambda x: x[1]["created_at"],
        )

        for key, _ in sorted_items[:items_to_remove]:
            del self._cache[key]


class RedisCache(CacheBackend):
    """Redis cache implementation for production."""

    def __init__(self, redis_client, default_ttl: int = 300):
        """
        Initialize Redis cache.

        Args:
            redis_client: Redis client instance
            default_ttl: Default time-to-live in seconds
        """
        self.redis = redis_client
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        """Get value from Redis."""
        try:
            value = self.redis.get(key)
            if value is None:
                return None
            return json.loads(value)
        except Exception as e:
            logger.error("cache_get_error", key=key, error=str(e))
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in Redis."""
        try:
            ttl = ttl or self.default_ttl
            serialized = json.dumps(value)
            self.redis.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error("cache_set_error", key=key, error=str(e))
            return False

    def delete(self, key: str) -> bool:
        """Delete value from Redis."""
        try:
            self.redis.delete(key)
            return True
        except Exception as e:
            logger.error("cache_delete_error", key=key, error=str(e))
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists in Redis."""
        try:
            return bool(self.redis.exists(key))
        except Exception as e:
            logger.error("cache_exists_error", key=key, error=str(e))
            return False

    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern."""
        try:
            keys = self.redis.keys(pattern)
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error("cache_clear_pattern_error", pattern=pattern, error=str(e))
            return 0


# Default cache instance (use Redis in production)
_default_cache: Optional[CacheBackend] = None


def get_cache() -> CacheBackend:
    """Get the default cache backend."""
    global _default_cache
    if _default_cache is None:
        # Use in-memory cache by default (replace with Redis in production)
        _default_cache = InMemoryCache()
    return _default_cache


def set_cache_backend(backend: CacheBackend) -> None:
    """Set the cache backend."""
    global _default_cache
    _default_cache = backend


def generate_cache_key(
    prefix: str,
    *args,
    **kwargs,
) -> str:
    """
    Generate a cache key from function arguments.

    Args:
        prefix: Key prefix
        *args: Positional arguments
        **kwargs: Keyword arguments

    Returns:
        Generated cache key
    """
    # Create a string representation of arguments
    key_parts = [prefix]

    for arg in args:
        key_parts.append(str(arg))

    for k, v in sorted(kwargs.items()):
        key_parts.append(f"{k}={v}")

    key_string = ":".join(key_parts)

    # Hash long keys
    if len(key_string) > 200:
        hash_value = hashlib.md5(key_string.encode()).hexdigest()
        return f"{prefix}:hash:{hash_value}"

    return key_string


def cached(
    prefix: str = "",
    ttl: int = 300,
    key_builder: Optional[Callable] = None,
    skip_cache: Optional[Callable] = None,
):
    """
    Decorator to cache function results.

    Args:
        prefix: Cache key prefix
        ttl: Time-to-live in seconds
        key_builder: Custom key builder function
        skip_cache: Function to determine if caching should be skipped

    Returns:
        Decorated function

    Example:
        @cached(prefix="user", ttl=600)
        async def get_user(user_id: str):
            return await db.get_user(user_id)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Check if caching should be skipped
            if skip_cache and skip_cache(*args, **kwargs):
                return await func(*args, **kwargs)

            # Generate cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                cache_key = generate_cache_key(
                    prefix or func.__name__,
                    *args,
                    **kwargs,
                )

            # Try to get from cache
            cache = get_cache()
            cached_result = cache.get(cache_key)

            if cached_result is not None:
                logger.debug("cache_hit", key=cache_key, function=func.__name__)
                return cached_result

            # Execute function and cache result
            logger.debug("cache_miss", key=cache_key, function=func.__name__)
            result = await func(*args, **kwargs)

            # Cache the result
            cache.set(cache_key, result, ttl)

            return result

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Check if caching should be skipped
            if skip_cache and skip_cache(*args, **kwargs):
                return func(*args, **kwargs)

            # Generate cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                cache_key = generate_cache_key(
                    prefix or func.__name__,
                    *args,
                    **kwargs,
                )

            # Try to get from cache
            cache = get_cache()
            cached_result = cache.get(cache_key)

            if cached_result is not None:
                logger.debug("cache_hit", key=cache_key, function=func.__name__)
                return cached_result

            # Execute function and cache result
            logger.debug("cache_miss", key=cache_key, function=func.__name__)
            result = func(*args, **kwargs)

            # Cache the result
            cache.set(cache_key, result, ttl)

            return result

        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def cache_result(
    key: str,
    ttl: int = 300,
):
    """
    Simple decorator with fixed cache key.

    Args:
        key: Fixed cache key
        ttl: Time-to-live in seconds

    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            cache = get_cache()
            cached_result = cache.get(key)

            if cached_result is not None:
                return cached_result

            result = await func(*args, **kwargs)
            cache.set(key, result, ttl)

            return result

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            cache = get_cache()
            cached_result = cache.get(key)

            if cached_result is not None:
                return cached_result

            result = func(*args, **kwargs)
            cache.set(key, result, ttl)

            return result

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def invalidate_cache(pattern: str) -> int:
    """
    Invalidate all cache entries matching a pattern.

    Args:
        pattern: Cache key pattern (supports wildcards)

    Returns:
        Number of keys invalidated
    """
    cache = get_cache()
    count = cache.clear_pattern(pattern)

    if count > 0:
        logger.info("cache_invalidated", pattern=pattern, count=count)

    return count


def cache_method_result(
    prefix: str = "",
    ttl: int = 300,
):
    """
    Decorator for caching class method results.
    Automatically includes 'self' attributes in cache key.

    Args:
        prefix: Cache key prefix
        ttl: Time-to-live in seconds

    Returns:
        Decorated method
    """
    def decorator(method: Callable) -> Callable:
        @functools.wraps(method)
        async def async_wrapper(self, *args, **kwargs):
            # Include object id in cache key
            obj_id = getattr(self, "id", id(self))
            cache_key = generate_cache_key(
                prefix or method.__name__,
                str(obj_id),
                *args,
                **kwargs,
            )

            cache = get_cache()
            cached_result = cache.get(cache_key)

            if cached_result is not None:
                return cached_result

            result = await method(self, *args, **kwargs)
            cache.set(cache_key, result, ttl)

            return result

        @functools.wraps(method)
        def sync_wrapper(self, *args, **kwargs):
            obj_id = getattr(self, "id", id(self))
            cache_key = generate_cache_key(
                prefix or method.__name__,
                str(obj_id),
                *args,
                **kwargs,
            )

            cache = get_cache()
            cached_result = cache.get(cache_key)

            if cached_result is not None:
                return cached_result

            result = method(self, *args, **kwargs)
            cache.set(cache_key, result, ttl)

            return result

        import asyncio
        if asyncio.iscoroutinefunction(method):
            return async_wrapper
        return sync_wrapper

    return decorator


__all__ = [
    "CacheBackend",
    "InMemoryCache",
    "RedisCache",
    "cached",
    "cache_method_result",
    "cache_result",
    "generate_cache_key",
    "get_cache",
    "invalidate_cache",
    "set_cache_backend",
]
