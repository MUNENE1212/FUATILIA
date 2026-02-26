"""
Health Check Module

Comprehensive health check endpoints for monitoring and orchestration.
"""
import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.logger import get_logger
from app.db.database import get_db

logger = get_logger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


class HealthStatus(str, Enum):
    """Health check status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class CheckType(str, Enum):
    """Types of health checks."""

    LIVENESS = "liveness"
    READINESS = "readiness"
    STARTUP = "startup"
    DEEP = "deep"


@dataclass
class HealthCheckResult:
    """Result of a health check."""

    name: str
    status: HealthStatus
    message: str = ""
    duration_ms: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class HealthCheckResponse(BaseModel):
    """Health check response model."""

    status: str
    timestamp: str
    version: str
    environment: str
    checks: List[Dict[str, Any]] = []
    duration_ms: float = 0.0


class HealthChecker:
    """
    Comprehensive health checker.

    Manages health checks for various system components.
    """

    def __init__(self):
        """Initialize health checker."""
        self._checks: Dict[str, Callable] = {}
        self._cache_ttl = 10  # seconds
        self._cache: Dict[str, tuple[float, HealthCheckResult]] = {}

    def register_check(self, name: str, check_func: Callable) -> None:
        """
        Register a health check function.

        Args:
            name: Check name
            check_func: Async function that returns HealthCheckResult
        """
        self._checks[name] = check_func

    async def run_check(self, name: str) -> HealthCheckResult:
        """
        Run a single health check.

        Args:
            name: Name of the check to run

        Returns:
            Health check result
        """
        if name not in self._checks:
            return HealthCheckResult(
                name=name,
                status=HealthStatus.UNHEALTHY,
                error=f"Unknown check: {name}",
            )

        # Check cache
        if name in self._cache:
            cached_time, cached_result = self._cache[name]
            if time.time() - cached_time < self._cache_ttl:
                return cached_result

        # Run check
        start_time = time.time()
        try:
            result = await self._checks[name]()
            result.duration_ms = (time.time() - start_time) * 1000
        except Exception as e:
            logger.error("health_check_failed", check=name, error=str(e))
            result = HealthCheckResult(
                name=name,
                status=HealthStatus.UNHEALTHY,
                error=str(e),
                duration_ms=(time.time() - start_time) * 1000,
            )

        # Cache result
        self._cache[name] = (time.time(), result)

        return result

    async def run_all_checks(self) -> List[HealthCheckResult]:
        """
        Run all registered health checks.

        Returns:
            List of health check results
        """
        tasks = [self.run_check(name) for name in self._checks]
        return await asyncio.gather(*tasks)


# Global health checker instance
health_checker = HealthChecker()


# Database health check
async def check_database() -> HealthCheckResult:
    """Check database connectivity and health."""
    start_time = time.time()

    try:
        from sqlalchemy import text
        from app.db.database import async_engine

        async with async_engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            result.fetchone()

        # Check connection pool
        pool_size = async_engine.pool.size()
        checked_out = async_engine.pool.checkedout()
        overflow = async_engine.pool.overflow()

        return HealthCheckResult(
            name="database",
            status=HealthStatus.HEALTHY,
            message="Database connection successful",
            duration_ms=(time.time() - start_time) * 1000,
            details={
                "pool_size": pool_size,
                "checked_out": checked_out,
                "overflow": overflow,
            },
        )

    except Exception as e:
        return HealthCheckResult(
            name="database",
            status=HealthStatus.UNHEALTHY,
            message="Database connection failed",
            error=str(e),
            duration_ms=(time.time() - start_time) * 1000,
        )


# Redis health check
async def check_redis() -> HealthCheckResult:
    """Check Redis connectivity and health."""
    start_time = time.time()

    try:
        import redis.asyncio as redis
        from app.core.config import settings

        client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )

        # Ping Redis
        await client.ping()

        # Get info
        info = await client.info()

        await client.close()

        return HealthCheckResult(
            name="redis",
            status=HealthStatus.HEALTHY,
            message="Redis connection successful",
            duration_ms=(time.time() - start_time) * 1000,
            details={
                "connected_clients": info.get("connected_clients"),
                "used_memory_human": info.get("used_memory_human"),
                "uptime_in_seconds": info.get("uptime_in_seconds"),
            },
        )

    except Exception as e:
        return HealthCheckResult(
            name="redis",
            status=HealthStatus.DEGRADED,
            message="Redis connection failed (non-critical)",
            error=str(e),
            duration_ms=(time.time() - start_time) * 1000,
        )


# ClickHouse health check
async def check_clickhouse() -> HealthCheckResult:
    """Check ClickHouse connectivity and health."""
    start_time = time.time()

    try:
        from clickhouse_driver import Client

        client = Client(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
        )

        # Execute simple query
        result = client.execute("SELECT 1")

        return HealthCheckResult(
            name="clickhouse",
            status=HealthStatus.HEALTHY,
            message="ClickHouse connection successful",
            duration_ms=(time.time() - start_time) * 1000,
        )

    except Exception as e:
        return HealthCheckResult(
            name="clickhouse",
            status=HealthStatus.DEGRADED,
            message="ClickHouse connection failed (analytics degraded)",
            error=str(e),
            duration_ms=(time.time() - start_time) * 1000,
        )


# Disk space health check
async def check_disk_space() -> HealthCheckResult:
    """Check available disk space."""
    start_time = time.time()

    try:
        import shutil

        # Check root filesystem
        total, used, free = shutil.disk_usage("/")
        usage_percent = (used / total) * 100

        if usage_percent > 90:
            status = HealthStatus.UNHEALTHY
            message = "Disk space critically low"
        elif usage_percent > 80:
            status = HealthStatus.DEGRADED
            message = "Disk space usage high"
        else:
            status = HealthStatus.HEALTHY
            message = "Disk space OK"

        return HealthCheckResult(
            name="disk_space",
            status=status,
            message=message,
            duration_ms=(time.time() - start_time) * 1000,
            details={
                "total_gb": round(total / (1024**3), 2),
                "used_gb": round(used / (1024**3), 2),
                "free_gb": round(free / (1024**3), 2),
                "usage_percent": round(usage_percent, 2),
            },
        )

    except Exception as e:
        return HealthCheckResult(
            name="disk_space",
            status=HealthStatus.UNHEALTHY,
            error=str(e),
            duration_ms=(time.time() - start_time) * 1000,
        )


# Memory health check
async def check_memory() -> HealthCheckResult:
    """Check memory usage."""
    start_time = time.time()

    try:
        import psutil

        memory = psutil.virtual_memory()

        if memory.percent > 90:
            status = HealthStatus.UNHEALTHY
            message = "Memory usage critically high"
        elif memory.percent > 80:
            status = HealthStatus.DEGRADED
            message = "Memory usage high"
        else:
            status = HealthStatus.HEALTHY
            message = "Memory OK"

        return HealthCheckResult(
            name="memory",
            status=status,
            message=message,
            duration_ms=(time.time() - start_time) * 1000,
            details={
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "used_percent": memory.percent,
            },
        )

    except Exception as e:
        return HealthCheckResult(
            name="memory",
            status=HealthStatus.HEALTHY,  # Non-critical
            error=str(e),
            duration_ms=(time.time() - start_time) * 1000,
        )


# External services health check
async def check_external_services() -> HealthCheckResult:
    """Check connectivity to external services."""
    start_time = time.time()

    import httpx

    services = {
        "payment_gateway": settings.PAYMENT_GATEWAY_URL,
        "email_service": settings.EMAIL_SERVICE_URL,
    }

    results = {}
    all_healthy = True

    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in services.items():
            if not url:
                continue

            try:
                response = await client.get(f"{url}/health")
                results[name] = {
                    "status": "healthy" if response.status_code == 200 else "unhealthy",
                    "response_time_ms": response.elapsed.total_seconds() * 1000,
                }
                if response.status_code != 200:
                    all_healthy = False
            except Exception as e:
                results[name] = {"status": "error", "error": str(e)}
                all_healthy = False

    return HealthCheckResult(
        name="external_services",
        status=HealthStatus.HEALTHY if all_healthy else HealthStatus.DEGRADED,
        message="External services check",
        duration_ms=(time.time() - start_time) * 1000,
        details=results,
    )


# Register default health checks
health_checker.register_check("database", check_database)
health_checker.register_check("redis", check_redis)
health_checker.register_check("clickhouse", check_clickhouse)
health_checker.register_check("disk_space", check_disk_space)
health_checker.register_check("memory", check_memory)
health_checker.register_check("external_services", check_external_services)


@router.get(
    "/",
    response_model=HealthCheckResponse,
    summary="Basic health check",
    description="Returns basic health status for load balancers",
)
async def health_check(response: Response):
    """
    Basic health check endpoint.

    Used by load balancers to verify the service is running.
    Returns 200 if healthy, 503 if unhealthy.
    """
    start_time = time.time()

    # Run only critical checks
    db_result = await health_checker.run_check("database")

    overall_status = HealthStatus.HEALTHY
    if db_result.status == HealthStatus.UNHEALTHY:
        overall_status = HealthStatus.UNHEALTHY
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthCheckResponse(
        status=overall_status.value,
        timestamp=datetime.utcnow().isoformat(),
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        checks=[{
            "name": db_result.name,
            "status": db_result.status.value,
            "message": db_result.message,
            "duration_ms": db_result.duration_ms,
        }],
        duration_ms=(time.time() - start_time) * 1000,
    )


@router.get(
    "/live",
    summary="Liveness probe",
    description="Kubernetes liveness probe - is the application running?",
)
async def liveness_probe(response: Response):
    """
    Liveness probe for Kubernetes.

    Returns 200 if the application process is running.
    This should be lightweight and not depend on external services.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Kubernetes readiness probe - is the application ready to receive traffic?",
)
async def readiness_probe(response: Response):
    """
    Readiness probe for Kubernetes.

    Returns 200 if the application can serve requests.
    Checks critical dependencies.
    """
    start_time = time.time()

    # Check critical services only
    checks = await asyncio.gather(
        health_checker.run_check("database"),
        health_checker.run_check("redis"),
    )

    # Determine overall status
    all_healthy = all(c.status != HealthStatus.UNHEALTHY for c in checks)

    if not all_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "ready" if all_healthy else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": [
            {
                "name": c.name,
                "status": c.status.value,
                "message": c.message,
            }
            for c in checks
        ],
        "duration_ms": (time.time() - start_time) * 1000,
    }


@router.get(
    "/startup",
    summary="Startup probe",
    description="Kubernetes startup probe - has the application finished starting?",
)
async def startup_probe(response: Response):
    """
    Startup probe for Kubernetes.

    Returns 200 once the application has finished starting up.
    Used to give applications time to initialize.
    """
    # Check if application is initialized
    from app.db.database import async_engine

    if async_engine is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "starting", "message": "Database not initialized"}

    return {
        "status": "started",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get(
    "/deep",
    response_model=HealthCheckResponse,
    summary="Deep health check",
    description="Comprehensive health check of all system components",
)
async def deep_health_check(response: Response):
    """
    Deep health check endpoint.

    Checks all registered health checks and returns detailed status.
    Used for monitoring and debugging.
    """
    start_time = time.time()

    # Run all checks
    results = await health_checker.run_all_checks()

    # Determine overall status
    has_unhealthy = any(r.status == HealthStatus.UNHEALTHY for r in results)
    has_degraded = any(r.status == HealthStatus.DEGRADED for r in results)

    if has_unhealthy:
        overall_status = HealthStatus.UNHEALTHY
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif has_degraded:
        overall_status = HealthStatus.DEGRADED
    else:
        overall_status = HealthStatus.HEALTHY

    return HealthCheckResponse(
        status=overall_status.value,
        timestamp=datetime.utcnow().isoformat(),
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        checks=[
            {
                "name": r.name,
                "status": r.status.value,
                "message": r.message,
                "duration_ms": round(r.duration_ms, 2),
                "details": r.details,
                "error": r.error,
            }
            for r in results
        ],
        duration_ms=round((time.time() - start_time) * 1000, 2),
    )


@router.get(
    "/components/{component}",
    summary="Component health check",
    description="Check health of a specific component",
)
async def component_health_check(component: str, response: Response):
    """
    Health check for a specific component.

    Args:
        component: Name of the component to check
    """
    result = await health_checker.run_check(component)

    if result.status == HealthStatus.UNHEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "name": result.name,
        "status": result.status.value,
        "message": result.message,
        "duration_ms": result.duration_ms,
        "details": result.details,
        "error": result.error,
        "timestamp": datetime.utcnow().isoformat(),
    }
