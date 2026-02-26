"""
Structured logging with structlog for SmartBiz v2
Includes audit logging for compliance
"""
import logging
from datetime import datetime
from enum import Enum
from typing import Any

import structlog
from structlog.types import EventDict, Processor

from app.core.config import settings


class LogLevel(str, Enum):
    """Log levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class AuditAction(str, Enum):
    """Audit log actions for compliance"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    IMPORT = "import"


def setup_logging() -> None:
    """Configure structured logging"""
    # Configure structlog
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.DEBUG:
        # Development: Pretty console output
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    else:
        # Production: JSON output
        processors = shared_processors + [
            structlog.processors.JSONRenderer()
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        level=logging.DEBUG if settings.DEBUG else logging.INFO,
    )

    # Silence noisy loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


# Audit logger for compliance
audit_logger = get_logger("audit")


async def log_audit_event(
    action: AuditAction,
    resource_type: str,
    resource_id: str | int | None,
    user_id: str | int,
    tenant_id: str | int,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> None:
    """
    Log audit event for compliance (GDPR, SOC 2, PCI DSS)

    Args:
        action: Type of action performed
        resource_type: Type of resource (e.g., "sale", "item", "user")
        resource_id: ID of affected resource
        user_id: ID of user performing action
        tenant_id: ID of tenant
        details: Additional details about the action
        ip_address: IP address of request
    """
    if not settings.AUDIT_LOG_ENABLED:
        return

    audit_event = {
        "event": "audit",
        "action": action.value,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "ip_address": ip_address,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if details:
        audit_event["details"] = details

    # Log to structured logger
    audit_logger.info(
        "audit_event",
        **audit_event
    )

    # In production, also persist to database for long-term storage
    # This will be implemented with the audit logging service


def log_security_event(
    event_type: str,
    severity: LogLevel,
    user_id: str | int | None = None,
    tenant_id: str | int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """
    Log security events for monitoring

    Args:
        event_type: Type of security event
        severity: Severity level
        user_id: User ID if applicable
        tenant_id: Tenant ID if applicable
        details: Additional details
    """
    security_logger = get_logger("security")

    security_event = {
        "event": "security",
        "event_type": event_type,
        "severity": severity.value,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if details:
        security_event["details"] = details

    # Log with appropriate level
    log_method = {
        LogLevel.DEBUG: security_logger.debug,
        LogLevel.INFO: security_logger.info,
        LogLevel.WARNING: security_logger.warning,
        LogLevel.ERROR: security_logger.error,
        LogLevel.CRITICAL: security_logger.critical,
    }[severity]

    log_method(**security_event)
