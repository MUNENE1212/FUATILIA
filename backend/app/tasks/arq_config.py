"""
Arq Background Tasks Configuration
Modern async task processing (replaces Celery)
"""
from datetime import timedelta
from typing import Any

from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import settings


async def startup(ctx: dict[str, Any]) -> None:
    """Initialize Arq worker on startup"""
    ctx['redis'] = await create_pool(RedisSettings.from_dsn(settings.ARQ_REDIS_URL))


async def shutdown(ctx: dict[str, Any]) -> None:
    """Cleanup Arq worker on shutdown"""
    await ctx['redis'].close()
    await ctx['redis'].close(wait=True)


async def process_sale_report(ctx: dict[str, Any], sale_id: int) -> None:
    """
    Generate sale report in background

    Args:
        ctx: Arq context
        sale_id: Sale ID to generate report for
    """
    # Import here to avoid circular imports
    from app.services.reporting_service import ReportingService

    reporting_service = ReportingService(ctx['db_session'])
    await reporting_service.generate_sale_report(sale_id)


async def send_daily_sales_summary(ctx: dict[str, Any], tenant_id: int) -> None:
    """
    Send daily sales summary email

    Args:
        ctx: Arq context
        tenant_id: Tenant ID to send summary for
    """
    from app.services.notification_service import NotificationService

    notification_service = NotificationService(ctx['db_session'])
    await notification_service.send_daily_summary(tenant_id)


async def update_analytics_cache(ctx: dict[str, Any], tenant_id: int) -> None:
    """
    Update analytics cache in background

    Args:
        ctx: Arq context
        tenant_id: Tenant ID to update cache for
    """
    from app.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService(ctx['db_session'], ctx['redis'])
    await analytics_service.update_cache(tenant_id)


async def check_low_stock_alerts(ctx: dict[str, Any], tenant_id: int) -> None:
    """
    Check for low stock items and send alerts

    Args:
        ctx: Arq context
        tenant_id: Tenant ID to check
    """
    from app.services.alert_service import AlertService

    alert_service = AlertService(ctx['db_session'], ctx['redis'])
    await alert_service.check_low_stock(tenant_id)


async def sync_to_clickhouse(ctx: dict[str, Any], table_name: str, batch_size: int = 1000) -> None:
    """
    Sync data from PostgreSQL to ClickHouse for analytics

    Args:
        ctx: Arq context
        table_name: Table to sync
        batch_size: Number of records to batch
    """
    from app.services.etl_service import ETLService

    etl_service = ETLService(ctx['db_session'], ctx['clickhouse'])
    await etl_service.sync_table(table_name, batch_size)


async def cleanup_old_audit_logs(ctx: dict[str, Any]) -> None:
    """
    Clean up old audit logs based on retention policy

    Args:
        ctx: Arq context
    """
    from app.services.audit_service import AuditService

    audit_service = AuditService(ctx['db_session'])
    await audit_service.cleanup_old_logs(
        retention_days=settings.AUDIT_LOG_RETENTION_DAYS
    )


async def generate_kpi_forecast(ctx: dict[str, Any], tenant_id: int) -> None:
    """
    Generate KPI forecasts using ML

    Args:
        ctx: Arq context
        tenant_id: Tenant ID to generate forecast for
    """
    from app.services.forecast_service import ForecastService

    forecast_service = ForecastService(ctx['db_session'], ctx['clickhouse'])
    await forecast_service.generate_forecasts(tenant_id)


# Arq worker configuration
class WorkerSettings:
    """
    Arq worker settings

    This replaces Celery configuration with a simpler, async-native approach
    """
    functions = [
        process_sale_report,
        send_daily_sales_summary,
        update_analytics_cache,
        check_low_stock_alerts,
        sync_to_clickhouse,
        cleanup_old_audit_logs,
        generate_kpi_forecast,
    ]

    on_startup = startup
    on_shutdown = shutdown

    # Retry configuration
    max_tries = 3
    retry_jobs = True

    # Queue configuration
    queue_read_limit = 100
    queue_read_timeout = timedelta(seconds=5)

    # Job timeout
    job_timeout = timedelta(minutes=10)

    # Health check
    health_check_interval = timedelta(minutes=1)

    # Redis settings
    redis_settings = RedisSettings.from_dsn(settings.ARQ_REDIS_URL)

    # Allow direct enqueue (for development)
    allow_abort_jobs = True
    ctx = {}  # Will be populated by on_startup


# Task enqueue helper
async def enqueue_task(function_name: str, *args: Any, **kwargs: Any) -> None:
    """
    Enqueue a background task

    Args:
        function_name: Name of function to call
        *args: Positional arguments
        **kwargs: Keyword arguments
    """
    from arq import create_pool
    from arq.connections import RedisSettings

    redis = await create_pool(RedisSettings.from_dsn(settings.ARQ_REDIS_URL))

    try:
        await redis.enqueue_job(function_name, *args, **kwargs)
    finally:
        await redis.close()


# Example usage:
# await enqueue_task('process_sale_report', sale_id=123)
# await enqueue_task('send_daily_sales_summary', tenant_id=456)
