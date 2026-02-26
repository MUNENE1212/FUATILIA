"""
Audit Logger Module

Comprehensive audit logging for security events, user actions,
and system changes.
"""
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class AuditEventType(str, Enum):
    """Types of audit events."""

    # Authentication events
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILURE = "auth.login.failure"
    LOGOUT = "auth.logout"
    PASSWORD_CHANGE = "auth.password.change"
    PASSWORD_RESET = "auth.password.reset"
    MFA_ENABLED = "auth.mfa.enabled"
    MFA_DISABLED = "auth.mfa.disabled"
    SESSION_TERMINATED = "auth.session.terminated"

    # Authorization events
    ACCESS_GRANTED = "auth.access.granted"
    ACCESS_DENIED = "auth.access.denied"
    PERMISSION_CHANGE = "auth.permission.change"
    ROLE_ASSIGNED = "auth.role.assigned"
    ROLE_REMOVED = "auth.role.removed"

    # User management events
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    USER_ACTIVATED = "user.activated"
    USER_DEACTIVATED = "user.deactivated"

    # Data events
    DATA_CREATED = "data.created"
    DATA_READ = "data.read"
    DATA_UPDATED = "data.updated"
    DATA_DELETED = "data.deleted"
    DATA_EXPORTED = "data.exported"
    DATA_IMPORTED = "data.imported"

    # System events
    SYSTEM_STARTUP = "system.startup"
    SYSTEM_SHUTDOWN = "system.shutdown"
    CONFIG_CHANGE = "system.config.change"
    BACKUP_CREATED = "system.backup.created"
    BACKUP_RESTORED = "system.backup.restored"

    # Security events
    SECURITY_ALERT = "security.alert"
    RATE_LIMIT_EXCEEDED = "security.rate_limit.exceeded"
    SUSPICIOUS_ACTIVITY = "security.suspicious_activity"
    IP_BLOCKED = "security.ip.blocked"
    IP_UNBLOCKED = "security.ip.unblocked"

    # API events
    API_KEY_CREATED = "api.key.created"
    API_KEY_REVOKED = "api.key.revoked"
    API_KEY_USED = "api.key.used"

    # Business events
    SALE_CREATED = "business.sale.created"
    SALE_VOIDED = "business.sale.voided"
    INVENTORY_ADJUSTED = "business.inventory.adjusted"
    REPORT_GENERATED = "business.report.generated"


class AuditSeverity(str, Enum):
    """Audit event severity levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AuditEvent:
    """
    Audit event data model.

    Captures all relevant information about an auditable event.
    """

    # Required fields
    event_id: str
    event_type: AuditEventType
    timestamp: datetime
    severity: AuditSeverity

    # Actor information
    user_id: Optional[UUID] = None
    tenant_id: Optional[UUID] = None
    username: Optional[str] = None
    session_id: Optional[str] = None

    # Request information
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_id: Optional[str] = None
    endpoint: Optional[str] = None
    http_method: Optional[str] = None

    # Target information
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    action: Optional[str] = None

    # Event details
    description: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    changes: Dict[str, Any] = field(default_factory=dict)
    previous_values: Dict[str, Any] = field(default_factory=dict)
    new_values: Dict[str, Any] = field(default_factory=dict)

    # Status
    success: bool = True
    error_message: Optional[str] = None

    # Additional context
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/transmission."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "user_id": str(self.user_id) if self.user_id else None,
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "username": self.username,
            "session_id": self.session_id,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "request_id": self.request_id,
            "endpoint": self.endpoint,
            "http_method": self.http_method,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "action": self.action,
            "description": self.description,
            "details": self._sanitize_dict(self.details),
            "changes": self._sanitize_dict(self.changes),
            "previous_values": self._sanitize_dict(self.previous_values),
            "new_values": self._sanitize_dict(self.new_values),
            "success": self.success,
            "error_message": self.error_message,
            "tags": self.tags,
            "metadata": self._sanitize_dict(self.metadata),
        }

    def _sanitize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive data from dictionary."""
        sensitive_keys = {
            "password",
            "password_hash",
            "token",
            "api_key",
            "secret",
            "credit_card",
            "ssn",
            "authorization",
        }

        sanitized = {}
        for key, value in data.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_dict(value)
            elif isinstance(value, UUID):
                sanitized[key] = str(value)
            else:
                sanitized[key] = value

        return sanitized


class AuditLogger:
    """
    Comprehensive audit logging system.

    Provides structured logging for all security-relevant events
    with configurable retention and storage backends.
    """

    # Events that should always be logged
    ALWAYS_LOG_EVENTS = {
        AuditEventType.LOGIN_SUCCESS,
        AuditEventType.LOGIN_FAILURE,
        AuditEventType.LOGOUT,
        AuditEventType.ACCESS_DENIED,
        AuditEventType.SECURITY_ALERT,
        AuditEventType.SUSPICIOUS_ACTIVITY,
    }

    def __init__(
        self,
        enabled: bool = True,
        log_to_console: bool = True,
        log_to_file: bool = True,
        retention_days: int = 365,
    ):
        """
        Initialize audit logger.

        Args:
            enabled: Whether audit logging is enabled
            log_to_console: Log to console output
            log_to_file: Log to file storage
            retention_days: Number of days to retain logs
        """
        self.enabled = enabled
        self.log_to_console = log_to_console
        self.log_to_file = log_to_file
        self.retention_days = retention_days

        # In-memory buffer for recent events (use proper storage in production)
        self._event_buffer: List[AuditEvent] = []
        self._max_buffer_size = 10000

    def log(
        self,
        event_type: AuditEventType,
        severity: AuditSeverity = AuditSeverity.INFO,
        user_id: Optional[UUID] = None,
        tenant_id: Optional[UUID] = None,
        **kwargs,
    ) -> AuditEvent:
        """
        Log an audit event.

        Args:
            event_type: Type of event
            severity: Event severity
            user_id: User who performed the action
            tenant_id: Tenant context
            **kwargs: Additional event data

        Returns:
            Created audit event
        """
        if not self.enabled:
            return self._create_disabled_event(event_type)

        event = AuditEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            timestamp=datetime.utcnow(),
            severity=severity,
            user_id=user_id,
            tenant_id=tenant_id,
            **kwargs,
        )

        # Store event
        self._store_event(event)

        # Log to console/file
        self._log_event(event)

        return event

    def log_auth_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[UUID] = None,
        username: Optional[str] = None,
        success: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log authentication-related events.

        Args:
            event_type: Authentication event type
            user_id: User ID
            username: Username attempted
            success: Whether the event was successful
            ip_address: Client IP address
            user_agent: Client user agent
            error_message: Error message if failed

        Returns:
            Created audit event
        """
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING

        return self.log(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
            tags=["authentication"],
        )

    def log_data_event(
        self,
        event_type: AuditEventType,
        resource_type: str,
        resource_id: str,
        user_id: Optional[UUID] = None,
        tenant_id: Optional[UUID] = None,
        changes: Optional[Dict[str, Any]] = None,
        previous_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Log data modification events.

        Args:
            event_type: Data event type
            resource_type: Type of resource being modified
            resource_id: Resource identifier
            user_id: User performing the action
            tenant_id: Tenant context
            changes: Summary of changes
            previous_values: Values before change
            new_values: Values after change

        Returns:
            Created audit event
        """
        return self.log(
            event_type=event_type,
            severity=AuditSeverity.INFO,
            user_id=user_id,
            tenant_id=tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            changes=changes or {},
            previous_values=previous_values or {},
            new_values=new_values or {},
            tags=["data_modification", resource_type],
        )

    def log_security_event(
        self,
        event_type: AuditEventType,
        description: str,
        severity: AuditSeverity = AuditSeverity.WARNING,
        user_id: Optional[UUID] = None,
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Log security-related events.

        Args:
            event_type: Security event type
            description: Description of the event
            severity: Event severity
            user_id: Related user ID
            ip_address: Client IP address
            details: Additional details

        Returns:
            Created audit event
        """
        return self.log(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            ip_address=ip_address,
            description=description,
            details=details or {},
            tags=["security"],
        )

    def log_api_event(
        self,
        event_type: AuditEventType,
        endpoint: str,
        http_method: str,
        user_id: Optional[UUID] = None,
        request_id: Optional[str] = None,
        success: bool = True,
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Log API-related events.

        Args:
            event_type: API event type
            endpoint: API endpoint
            http_method: HTTP method
            user_id: User making the request
            request_id: Request identifier
            success: Whether the request was successful
            ip_address: Client IP address
            details: Additional details

        Returns:
            Created audit event
        """
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING

        return self.log(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            endpoint=endpoint,
            http_method=http_method,
            request_id=request_id,
            ip_address=ip_address,
            success=success,
            details=details or {},
            tags=["api"],
        )

    def query_events(
        self,
        user_id: Optional[UUID] = None,
        tenant_id: Optional[UUID] = None,
        event_types: Optional[List[AuditEventType]] = None,
        severity: Optional[AuditSeverity] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        resource_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        """
        Query audit events with filters.

        Args:
            user_id: Filter by user ID
            tenant_id: Filter by tenant ID
            event_types: Filter by event types
            severity: Filter by severity
            start_date: Filter by start date
            end_date: Filter by end date
            resource_type: Filter by resource type
            limit: Maximum number of events to return

        Returns:
            List of matching audit events
        """
        filtered = []

        for event in reversed(self._event_buffer):
            if len(filtered) >= limit:
                break

            if user_id and event.user_id != user_id:
                continue
            if tenant_id and event.tenant_id != tenant_id:
                continue
            if event_types and event.event_type not in event_types:
                continue
            if severity and event.severity != severity:
                continue
            if start_date and event.timestamp < start_date:
                continue
            if end_date and event.timestamp > end_date:
                continue
            if resource_type and event.resource_type != resource_type:
                continue

            filtered.append(event)

        return filtered

    def get_user_activity(
        self,
        user_id: UUID,
        limit: int = 50,
    ) -> List[AuditEvent]:
        """
        Get recent activity for a user.

        Args:
            user_id: User ID
            limit: Maximum events to return

        Returns:
            List of user's recent events
        """
        return self.query_events(user_id=user_id, limit=limit)

    def _store_event(self, event: AuditEvent) -> None:
        """Store event in buffer (and external storage in production)."""
        self._event_buffer.append(event)

        # Trim buffer if too large
        if len(self._event_buffer) > self._max_buffer_size:
            self._event_buffer = self._event_buffer[-self._max_buffer_size :]

    def _log_event(self, event: AuditEvent) -> None:
        """Log event to console/file."""
        log_data = event.to_dict()

        if self.log_to_console:
            if event.severity == AuditSeverity.CRITICAL:
                logger.critical("audit_event", **log_data)
            elif event.severity == AuditSeverity.ERROR:
                logger.error("audit_event", **log_data)
            elif event.severity == AuditSeverity.WARNING:
                logger.warning("audit_event", **log_data)
            else:
                logger.info("audit_event", **log_data)

    def _create_disabled_event(self, event_type: AuditEventType) -> AuditEvent:
        """Create a placeholder event when logging is disabled."""
        return AuditEvent(
            event_id="disabled",
            event_type=event_type,
            timestamp=datetime.utcnow(),
            severity=AuditSeverity.DEBUG,
        )


# Default audit logger instance
default_audit_logger = AuditLogger()


def log_audit_event(
    event_type: AuditEventType,
    severity: AuditSeverity = AuditSeverity.INFO,
    **kwargs,
) -> AuditEvent:
    """Log audit event using default logger."""
    return default_audit_logger.log(event_type, severity, **kwargs)


__all__ = [
    "AuditEvent",
    "AuditEventType",
    "AuditLogger",
    "AuditSeverity",
    "log_audit_event",
]
