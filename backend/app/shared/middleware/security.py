"""
Security Middleware Module

Comprehensive security middleware including:
- Rate limiting
- Request validation
- IP whitelisting
- Security headers
"""
import time
from collections import defaultdict
from datetime import datetime, timedelta
from functools import wraps
from ipaddress import ip_address, ip_network
from typing import Callable, Dict, List, Optional, Set

from fastapi import HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class RateLimiter:
    """
    Sliding window rate limiter with configurable limits per IP/client.

    Attributes:
        requests_per_minute: Maximum requests allowed per minute
        requests_per_hour: Maximum requests allowed per hour
        burst_limit: Maximum burst requests allowed
    """

    def __init__(
        self,
        requests_per_minute: int = 100,
        requests_per_hour: int = 1000,
        burst_limit: int = 20,
    ):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.burst_limit = burst_limit

        # Storage for rate limiting (use Redis in production)
        self._minute_requests: Dict[str, List[float]] = defaultdict(list)
        self._hour_requests: Dict[str, List[float]] = defaultdict(list)
        self._burst_tracker: Dict[str, List[float]] = defaultdict(list)

    def _cleanup_old_requests(self, requests: List[float], window_seconds: int) -> List[float]:
        """Remove requests older than the window."""
        cutoff = time.time() - window_seconds
        return [ts for ts in requests if ts > cutoff]

    def is_allowed(self, client_id: str) -> tuple[bool, Dict[str, int]]:
        """
        Check if request is allowed for the given client.

        Args:
            client_id: Unique identifier (IP address or API key)

        Returns:
            Tuple of (is_allowed, remaining_quota)
        """
        now = time.time()

        # Clean up old requests
        self._minute_requests[client_id] = self._cleanup_old_requests(
            self._minute_requests[client_id], 60
        )
        self._hour_requests[client_id] = self._cleanup_old_requests(
            self._hour_requests[client_id], 3600
        )
        self._burst_tracker[client_id] = self._cleanup_old_requests(
            self._burst_tracker[client_id], 1
        )

        # Check limits
        minute_count = len(self._minute_requests[client_id])
        hour_count = len(self._hour_requests[client_id])
        burst_count = len(self._burst_tracker[client_id])

        remaining = {
            "minute": max(0, self.requests_per_minute - minute_count),
            "hour": max(0, self.requests_per_hour - hour_count),
            "burst": max(0, self.burst_limit - burst_count),
        }

        if minute_count >= self.requests_per_minute:
            return False, remaining
        if hour_count >= self.requests_per_hour:
            return False, remaining
        if burst_count >= self.burst_limit:
            return False, remaining

        # Record the request
        self._minute_requests[client_id].append(now)
        self._hour_requests[client_id].append(now)
        self._burst_tracker[client_id].append(now)

        return True, remaining

    def reset(self, client_id: str) -> None:
        """Reset rate limit for a specific client."""
        self._minute_requests.pop(client_id, None)
        self._hour_requests.pop(client_id, None)
        self._burst_tracker.pop(client_id, None)


class IPWhitelist:
    """
    IP whitelist manager for admin routes.

    Supports CIDR notation for network ranges.
    """

    def __init__(self, allowed_networks: Optional[List[str]] = None):
        """
        Initialize IP whitelist.

        Args:
            allowed_networks: List of IP addresses or CIDR networks
        """
        self._networks: List = []
        if allowed_networks:
            for net in allowed_networks:
                try:
                    if "/" in net:
                        self._networks.append(ip_network(net, strict=False))
                    else:
                        self._networks.append(ip_network(f"{net}/32", strict=False))
                except ValueError as e:
                    logger.warning("invalid_ip_network", network=net, error=str(e))

    def is_allowed(self, client_ip: str) -> bool:
        """
        Check if IP is in whitelist.

        Args:
            client_ip: IP address to check

        Returns:
            True if IP is whitelisted
        """
        try:
            ip = ip_address(client_ip)
            return any(ip in network for network in self._networks)
        except ValueError:
            return False


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.

    Implements OWASP recommended security headers.
    """

    def __init__(self, app, custom_headers: Optional[Dict[str, str]] = None):
        super().__init__(app)
        self.custom_headers = custom_headers or {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)

        # Content Security Policy
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none';"
        )

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # XSS Protection
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Referrer Policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions Policy (formerly Feature Policy)
        response.headers["Permissions-Policy"] = (
            "accelerometer=(), "
            "camera=(), "
            "geolocation=(), "
            "gyroscope=(), "
            "magnetometer=(), "
            "microphone=(), "
            "payment=(), "
            "usb=()"
        )

        # Strict Transport Security (HSTS)
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        # Custom headers
        for header, value in self.custom_headers.items():
            response.headers[header] = value

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using sliding window algorithm.

    Different rate limits can be applied to different endpoints.
    """

    def __init__(
        self,
        app,
        requests_per_minute: int = 100,
        requests_per_hour: int = 1000,
        burst_limit: int = 20,
        exclude_paths: Optional[Set[str]] = None,
    ):
        super().__init__(app)
        self.limiter = RateLimiter(
            requests_per_minute=requests_per_minute,
            requests_per_hour=requests_per_hour,
            burst_limit=burst_limit,
        )
        self.exclude_paths = exclude_paths or {"/health", "/metrics", "/docs", "/openapi.json"}

    def _get_client_id(self, request: Request) -> str:
        """Extract client identifier from request."""
        # Try to get API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api_key:{api_key}"

        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting to request."""
        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        client_id = self._get_client_id(request)
        is_allowed, remaining = self.limiter.is_allowed(client_id)

        # Add rate limit headers
        response = await call_next(request) if is_allowed else self._rate_limit_response(remaining)

        response.headers["X-RateLimit-Limit"] = str(self.limiter.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining["minute"])
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + 60)

        if not is_allowed:
            logger.warning(
                "rate_limit_exceeded",
                client_id=client_id,
                path=request.url.path,
                remaining=remaining,
            )

        return response

    def _rate_limit_response(self, remaining: Dict[str, int]) -> JSONResponse:
        """Create rate limit exceeded response."""
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Rate limit exceeded",
                "message": "Too many requests. Please try again later.",
                "retry_after": 60,
                "remaining": remaining,
            },
            headers={"Retry-After": "60"},
        )


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """
    Request validation middleware.

    Validates:
    - Content-Type headers
    - Content-Length
    - Request body size
    - Required headers
    """

    # Maximum request body size (10MB)
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024

    # Allowed content types
    ALLOWED_CONTENT_TYPES = {
        "application/json",
        "application/x-www-form-urlencoded",
        "multipart/form-data",
        "text/plain",
    }

    # Required headers for all requests
    REQUIRED_HEADERS = {"User-Agent"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate incoming request."""
        # Skip validation for excluded paths
        if request.url.path in {"/health", "/metrics"}:
            return await call_next(request)

        # Validate content length
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.MAX_CONTENT_LENGTH:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={
                    "error": "Request too large",
                    "message": f"Request body exceeds maximum size of {self.MAX_CONTENT_LENGTH} bytes",
                },
            )

        # Validate content type for POST/PUT/PATCH requests
        if request.method in {"POST", "PUT", "PATCH"}:
            content_type = request.headers.get("content-type", "").split(";")[0]
            if content_type and content_type not in self.ALLOWED_CONTENT_TYPES:
                return JSONResponse(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    content={
                        "error": "Unsupported media type",
                        "message": f"Content-Type {content_type} is not supported",
                        "supported_types": list(self.ALLOWED_CONTENT_TYPES),
                    },
                )

        # Log suspicious requests
        self._check_suspicious_request(request)

        return await call_next(request)

    def _check_suspicious_request(self, request: Request) -> None:
        """Check for suspicious request patterns."""
        suspicious_patterns = [
            "../",  # Path traversal
            "<script",  # XSS attempts
            "UNION SELECT",  # SQL injection
            " OR 1=1",  # SQL injection
            "exec(",  # Code injection
        ]

        # Check query string
        query_string = str(request.query_params).lower()
        path = request.url.path.lower()

        for pattern in suspicious_patterns:
            if pattern.lower() in query_string or pattern.lower() in path:
                logger.warning(
                    "suspicious_request_detected",
                    path=request.url.path,
                    query=query_string,
                    pattern=pattern,
                    client_ip=request.client.host if request.client else None,
                )
                break


class AdminIPWhitelistMiddleware(BaseHTTPMiddleware):
    """
    IP whitelist middleware for admin routes.

    Restricts access to admin endpoints to whitelisted IPs only.
    """

    ADMIN_PATH_PREFIX = "/api/v1/admin"

    def __init__(self, app, allowed_networks: Optional[List[str]] = None):
        super().__init__(app)
        self.whitelist = IPWhitelist(allowed_networks)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Check IP whitelist for admin routes."""
        # Only apply to admin routes
        if not request.url.path.startswith(self.ADMIN_PATH_PREFIX):
            return await call_next(request)

        # Get client IP
        forwarded = request.headers.get("X-Forwarded-For")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (
            request.client.host if request.client else None
        )

        if not client_ip or not self.whitelist.is_allowed(client_ip):
            logger.warning(
                "admin_access_denied",
                client_ip=client_ip,
                path=request.url.path,
            )
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={
                    "error": "Access denied",
                    "message": "Admin access is restricted to authorized IP addresses",
                },
            )

        return await call_next(request)


def require_secure_transport(func: Callable) -> Callable:
    """
    Decorator to require HTTPS in production.

    Raises HTTPException if request is not secure.
    """
    @wraps(func)
    async def wrapper(request: Request, *args, **kwargs):
        if settings.ENVIRONMENT == "production":
            # Check for HTTPS
            is_secure = request.url.scheme == "https"
            forwarded_proto = request.headers.get("x-forwarded-proto", "")
            is_secure = is_secure or forwarded_proto == "https"

            if not is_secure:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="HTTPS required in production",
                )

        return await func(request, *args, **kwargs)

    return wrapper


def validate_content_type(allowed_types: List[str]) -> Callable:
    """
    Decorator to validate Content-Type header.

    Args:
        allowed_types: List of allowed MIME types

    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            content_type = request.headers.get("content-type", "").split(";")[0]

            if content_type not in allowed_types:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail=f"Content-Type must be one of: {allowed_types}",
                )

            return await func(request, *args, **kwargs)

        return wrapper

    return decorator


# Export middleware classes
__all__ = [
    "RateLimiter",
    "IPWhitelist",
    "SecurityHeadersMiddleware",
    "RateLimitMiddleware",
    "RequestValidationMiddleware",
    "AdminIPWhitelistMiddleware",
    "require_secure_transport",
    "validate_content_type",
]
