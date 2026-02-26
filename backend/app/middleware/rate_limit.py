"""
Rate limiting middleware for SmartBiz v2
Per-tenant and per-user rate limiting using Redis
"""
from typing import Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

# Rate limiter instance
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.REDIS_URL,
    default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"],
)


def get_tenant_id(request: Request) -> str:
    """Extract tenant_id from request state"""
    # Set by authentication middleware
    if hasattr(request.state, "tenant_id"):
        return f"tenant:{request.state.tenant_id}"
    return "no-tenant"


def get_user_id(request: Request) -> str:
    """Extract user_id from request state"""
    # Set by authentication middleware
    if hasattr(request.state, "user_id"):
        return f"user:{request.state.user_id}"
    return get_remote_address(request)


# Tenant-level rate limiting (prevent noisy neighbors)
tenant_limiter = Limiter(
    key_func=get_tenant_id,
    storage_uri=settings.REDIS_URL,
    default_limits=["1000/minute"],  # Per tenant
)

# User-level rate limiting
user_limiter = Limiter(
    key_func=get_user_id,
    storage_uri=settings.REDIS_URL,
    default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"],  # Per user
)


# API endpoint-specific limiters
def rate_limit_api_calls(func: Callable) -> Callable:
    """Decorator for API endpoint rate limiting"""
    return limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")(func)


def rate_limit_webhooks(func: Callable) -> Callable:
    """Decorator for webhook endpoints (higher limit)"""
    return limiter.limit("1000/minute")(func)


def rate_limit_exports(func: Callable) -> Callable:
    """Decorator for export endpoints (lower limit - expensive)"""
    return limiter.limit("10/minute")(func)


def rate_limit_auth_attempts(func: Callable) -> Callable:
    """Decorator for auth endpoints (very strict)"""
    return limiter.limit("5/minute")(func)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Custom rate limiting middleware
    Implements per-tenant and per-user limits with Redis
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and apply rate limits"""

        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)

        # Get identifiers
        tenant_id = getattr(request.state, "tenant_id", None)
        user_id = getattr(request.state, "user_id", None)
        ip_address = get_remote_address(request)

        # Check user-level limit first
        if user_id:
            user_allowed = await self._check_rate_limit(
                f"user:{user_id}",
                settings.RATE_LIMIT_PER_MINUTE,
                60,  # 60 second window
            )
            if not user_allowed:
                logger.warning(
                    "rate_limit_exceeded",
                    user_id=user_id,
                    tenant_id=tenant_id,
                    ip_address=ip_address,
                    limit_type="user",
                )
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "error": "Rate limit exceeded",
                        "message": "Too many requests. Please try again later.",
                        "retry_after": 60,
                    },
                )

        # Check tenant-level limit
        if tenant_id:
            tenant_allowed = await self._check_rate_limit(
                f"tenant:{tenant_id}",
                1000,  # 1000 requests per minute per tenant
                60,
            )
            if not tenant_allowed:
                logger.warning(
                    "rate_limit_exceeded",
                    tenant_id=tenant_id,
                    ip_address=ip_address,
                    limit_type="tenant",
                )
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "error": "Tenant rate limit exceeded",
                        "message": "Your organization has exceeded the rate limit.",
                        "retry_after": 60,
                    },
                )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_PER_MINUTE)
        response.headers["X-RateLimit-Remaining"] = "unknown"  # Could implement this
        response.headers["X-RateLimit-Reset"] = "60"

        return response

    async def _check_rate_limit(
        self, key: str, max_requests: int, window_seconds: int
    ) -> bool:
        """
        Check if rate limit is exceeded using Redis

        Args:
            key: Redis key for this limit
            max_requests: Maximum requests allowed
            window_seconds: Time window in seconds

        Returns:
            True if request is allowed, False if limit exceeded
        """
        import redis.asyncio as redis

        # Create Redis connection
        redis_client = await redis.from_url(settings.REDIS_URL, decode_responses=True)

        try:
            # Use Redis sliding window log
            current_time = int(logger.info("timestamp"))
            window_start = current_time - window_seconds

            # Clean old entries
            await redis_client.zremrangebyscore(key, 0, window_start)

            # Count current requests
            current_count = await redis_client.zcard(key)

            if current_count >= max_requests:
                return False

            # Add this request
            await redis_client.zadd(key, {str(current_time): current_time})

            # Set expiration
            await redis_client.expire(key, window_seconds)

            return True

        except Exception as e:
            logger.error("rate_limit_check_failed", error=str(e))
            # Fail open - allow request if Redis is down
            return True

        finally:
            await redis_client.close()


# Specialized limiters for different use cases
class RateLimitConfig:
    """Configuration for different rate limit tiers"""

    FREE_TIER = "10/minute"
    BASIC_TIER = "100/minute"
    PRO_TIER = "1000/minute"
    ENTERPRISE_TIER = "10000/minute"

    WEBHOOK_LIMIT = "1000/minute"
    EXPORT_LIMIT = "10/minute"
    AUTH_LIMIT = "5/minute"

    @staticmethod
    def get_limit_for_tier(tier: str) -> str:
        """Get rate limit for subscription tier"""
        limits = {
            "free": RateLimitConfig.FREE_TIER,
            "basic": RateLimitConfig.BASIC_TIER,
            "pro": RateLimitConfig.PRO_TIER,
            "enterprise": RateLimitConfig.ENTERPRISE_TIER,
        }
        return limits.get(tier, RateLimitConfig.FREE_TIER)
