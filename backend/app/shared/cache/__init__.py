"""
Cache Package

Caching utilities for performance optimization.
"""
from app.shared.cache.cache_decorators import (
    CacheBackend,
    InMemoryCache,
    RedisCache,
    cached,
    cache_method_result,
    cache_result,
    generate_cache_key,
    get_cache,
    invalidate_cache,
    set_cache_backend,
)
from app.shared.cache.cache_invalidation import (
    CacheInvalidator,
    InvalidationEvent,
    InvalidationRule,
    InvalidationStrategy,
    create_common_rules,
    default_invalidator,
)
from app.shared.cache.query_optimizer import (
    NPlusOneDetector,
    QueryMetrics,
    QueryOptimizer,
    QueryOptimizationLevel,
    QueryPlan,
    QueryType,
    track_query_performance,
)

__all__ = [
    # Cache decorators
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
    # Cache invalidation
    "CacheInvalidator",
    "InvalidationEvent",
    "InvalidationRule",
    "InvalidationStrategy",
    "create_common_rules",
    "default_invalidator",
    # Query optimizer
    "NPlusOneDetector",
    "QueryMetrics",
    "QueryOptimizer",
    "QueryOptimizationLevel",
    "QueryPlan",
    "QueryType",
    "track_query_performance",
]
