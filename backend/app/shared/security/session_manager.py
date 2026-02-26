"""
Session Manager Module

Manages user sessions with timeout, concurrent session limits,
and secure session handling.
"""
import hashlib
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class SessionStatus(str, Enum):
    """Session status enumeration."""

    ACTIVE = "active"
    IDLE = "idle"
    EXPIRED = "expired"
    TERMINATED = "terminated"
    REVOKED = "revoked"


@dataclass
class SessionConfig:
    """
    Session configuration settings.

    Defines session behavior and security parameters.
    """

    # Timeouts (in seconds)
    absolute_timeout: int = 28800  # 8 hours
    idle_timeout: int = 1800  # 30 minutes
    renewal_threshold: int = 300  # 5 minutes before idle timeout

    # Concurrent sessions
    max_concurrent_sessions: int = 5
    max_concurrent_sessions_per_device: int = 3

    # Security settings
    session_token_length: int = 32
    require_secure_cookie: bool = True
    cookie_httponly: bool = True
    cookie_samesite: str = "strict"
    cookie_name: str = "session_id"

    # Refresh settings
    refresh_on_activity: bool = True
    max_refresh_count: int = 100


class SessionData(BaseModel):
    """Session data model."""

    session_id: str
    user_id: UUID
    tenant_id: Optional[UUID] = None
    created_at: datetime
    last_activity: datetime
    expires_at: datetime
    status: SessionStatus = SessionStatus.ACTIVE

    # Device and location info
    device_id: Optional[str] = None
    device_type: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    location: Optional[str] = None

    # Session metadata
    refresh_count: int = 0
    parent_session_id: Optional[str] = None
    metadata: Dict = field(default_factory=dict)


class SessionManager:
    """
    Session manager with concurrent session limits and timeout handling.

    Provides secure session management with:
    - Configurable timeouts (absolute and idle)
    - Concurrent session limits
    - Device tracking
    - Session revocation
    - Audit logging
    """

    def __init__(self, config: Optional[SessionConfig] = None):
        """
        Initialize session manager.

        Args:
            config: Session configuration
        """
        self.config = config or SessionConfig()

        # Session storage (use Redis in production)
        self._sessions: Dict[str, SessionData] = {}
        self._user_sessions: Dict[UUID, Set[str]] = {}  # user_id -> session_ids
        self._device_sessions: Dict[str, Set[str]] = {}  # device_id -> session_ids

    def create_session(
        self,
        user_id: UUID,
        tenant_id: Optional[UUID] = None,
        device_id: Optional[str] = None,
        device_type: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        location: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> SessionData:
        """
        Create a new session for a user.

        Args:
            user_id: User ID
            tenant_id: Tenant ID (for multi-tenancy)
            device_id: Device identifier
            device_type: Type of device (mobile, desktop, etc.)
            ip_address: Client IP address
            user_agent: Client user agent
            location: Geographic location
            metadata: Additional session metadata

        Returns:
            Created session data

        Raises:
            ValueError: If concurrent session limit exceeded
        """
        now = datetime.utcnow()

        # Check concurrent session limits
        self._enforce_concurrent_limits(user_id, device_id)

        # Generate session token
        session_id = self._generate_session_token()

        # Create session
        session = SessionData(
            session_id=session_id,
            user_id=user_id,
            tenant_id=tenant_id,
            created_at=now,
            last_activity=now,
            expires_at=now + timedelta(seconds=self.config.absolute_timeout),
            device_id=device_id,
            device_type=device_type,
            ip_address=ip_address,
            user_agent=user_agent,
            location=location,
            metadata=metadata or {},
        )

        # Store session
        self._sessions[session_id] = session

        # Update indexes
        if user_id not in self._user_sessions:
            self._user_sessions[user_id] = set()
        self._user_sessions[user_id].add(session_id)

        if device_id:
            if device_id not in self._device_sessions:
                self._device_sessions[device_id] = set()
            self._device_sessions[device_id].add(session_id)

        logger.info(
            "session_created",
            session_id=session_id,
            user_id=str(user_id),
            device_id=device_id,
            ip_address=ip_address,
        )

        return session

    def get_session(self, session_id: str) -> Optional[SessionData]:
        """
        Get session by ID.

        Args:
            session_id: Session identifier

        Returns:
            Session data if found and valid, None otherwise
        """
        session = self._sessions.get(session_id)
        if not session:
            return None

        # Check if expired
        if self._is_session_expired(session):
            self._expire_session(session_id)
            return None

        return session

    def validate_session(self, session_id: str) -> Tuple[bool, Optional[SessionData], Optional[str]]:
        """
        Validate a session and optionally refresh it.

        Args:
            session_id: Session identifier

        Returns:
            Tuple of (is_valid, session_data, error_message)
        """
        session = self.get_session(session_id)

        if not session:
            return False, None, "Session not found"

        if session.status != SessionStatus.ACTIVE:
            return False, session, f"Session is {session.status.value}"

        now = datetime.utcnow()

        # Check absolute timeout
        if now > session.expires_at:
            self._expire_session(session_id)
            return False, session, "Session expired (absolute timeout)"

        # Check idle timeout
        idle_duration = (now - session.last_activity).total_seconds()
        if idle_duration > self.config.idle_timeout:
            self._expire_session(session_id)
            return False, session, "Session expired (idle timeout)"

        # Update last activity
        if self.config.refresh_on_activity:
            session.last_activity = now
            session.refresh_count += 1

        return True, session, None

    def refresh_session(self, session_id: str) -> Optional[SessionData]:
        """
        Refresh a session, extending its lifetime.

        Args:
            session_id: Session identifier

        Returns:
            Refreshed session data, or None if invalid
        """
        session = self.get_session(session_id)
        if not session:
            return None

        # Check refresh count
        if session.refresh_count >= self.config.max_refresh_count:
            logger.warning(
                "session_refresh_limit_reached",
                session_id=session_id,
                user_id=str(session.user_id),
            )
            return None

        # Refresh session
        now = datetime.utcnow()
        session.last_activity = now
        session.refresh_count += 1

        # Extend expiration if within threshold
        remaining_time = (session.expires_at - now).total_seconds()
        if remaining_time < self.config.renewal_threshold:
            session.expires_at = now + timedelta(seconds=self.config.absolute_timeout)

        logger.info(
            "session_refreshed",
            session_id=session_id,
            user_id=str(session.user_id),
            refresh_count=session.refresh_count,
        )

        return session

    def terminate_session(self, session_id: str, reason: str = "user_logout") -> bool:
        """
        Terminate a session.

        Args:
            session_id: Session identifier
            reason: Reason for termination

        Returns:
            True if session was terminated
        """
        session = self._sessions.get(session_id)
        if not session:
            return False

        session.status = SessionStatus.TERMINATED

        logger.info(
            "session_terminated",
            session_id=session_id,
            user_id=str(session.user_id),
            reason=reason,
        )

        # Remove from indexes
        self._remove_from_indexes(session)

        return True

    def revoke_all_user_sessions(
        self, user_id: UUID, except_session_id: Optional[str] = None
    ) -> int:
        """
        Revoke all sessions for a user.

        Args:
            user_id: User ID
            except_session_id: Session to keep active

        Returns:
            Number of sessions revoked
        """
        session_ids = self._user_sessions.get(user_id, set()).copy()
        revoked_count = 0

        for session_id in session_ids:
            if session_id != except_session_id:
                session = self._sessions.get(session_id)
                if session and session.status == SessionStatus.ACTIVE:
                    session.status = SessionStatus.REVOKED
                    self._remove_from_indexes(session)
                    revoked_count += 1

        logger.info(
            "sessions_revoked",
            user_id=str(user_id),
            count=revoked_count,
            except_session=except_session_id,
        )

        return revoked_count

    def get_user_sessions(self, user_id: UUID) -> List[SessionData]:
        """
        Get all active sessions for a user.

        Args:
            user_id: User ID

        Returns:
            List of active sessions
        """
        session_ids = self._user_sessions.get(user_id, set())
        sessions = []

        for session_id in session_ids:
            session = self._sessions.get(session_id)
            if session and session.status == SessionStatus.ACTIVE:
                if not self._is_session_expired(session):
                    sessions.append(session)

        return sessions

    def cleanup_expired_sessions(self) -> int:
        """
        Remove all expired sessions from storage.

        Returns:
            Number of sessions cleaned up
        """
        now = datetime.utcnow()
        expired_count = 0

        sessions_to_remove = [
            session_id
            for session_id, session in self._sessions.items()
            if self._is_session_expired(session) or session.status in (
                SessionStatus.EXPIRED,
                SessionStatus.TERMINATED,
                SessionStatus.REVOKED,
            )
        ]

        for session_id in sessions_to_remove:
            session = self._sessions.pop(session_id, None)
            if session:
                self._remove_from_indexes(session)
                expired_count += 1

        if expired_count > 0:
            logger.info("sessions_cleaned_up", count=expired_count)

        return expired_count

    def _generate_session_token(self) -> str:
        """Generate a secure session token."""
        return secrets.token_hex(self.config.session_token_length)

    def _is_session_expired(self, session: SessionData) -> bool:
        """Check if session is expired."""
        now = datetime.utcnow()

        # Check absolute timeout
        if now > session.expires_at:
            return True

        # Check idle timeout
        idle_duration = (now - session.last_activity).total_seconds()
        if idle_duration > self.config.idle_timeout:
            return True

        return False

    def _expire_session(self, session_id: str) -> None:
        """Mark session as expired."""
        session = self._sessions.get(session_id)
        if session:
            session.status = SessionStatus.EXPIRED
            self._remove_from_indexes(session)

            logger.info(
                "session_expired",
                session_id=session_id,
                user_id=str(session.user_id),
            )

    def _enforce_concurrent_limits(
        self, user_id: UUID, device_id: Optional[str]
    ) -> None:
        """Enforce concurrent session limits."""
        # Get current active sessions
        user_sessions = self.get_user_sessions(user_id)

        # Check total limit
        if len(user_sessions) >= self.config.max_concurrent_sessions:
            # Terminate oldest session
            oldest = min(user_sessions, key=lambda s: s.created_at)
            self.terminate_session(oldest.session_id, "concurrent_limit_exceeded")

        # Check device limit
        if device_id:
            device_session_ids = self._device_sessions.get(device_id, set())
            device_sessions = [
                self._sessions[sid]
                for sid in device_session_ids
                if sid in self._sessions
                and self._sessions[sid].status == SessionStatus.ACTIVE
                and not self._is_session_expired(self._sessions[sid])
            ]

            if len(device_sessions) >= self.config.max_concurrent_sessions_per_device:
                oldest = min(device_sessions, key=lambda s: s.created_at)
                self.terminate_session(oldest.session_id, "device_limit_exceeded")

    def _remove_from_indexes(self, session: SessionData) -> None:
        """Remove session from all indexes."""
        if session.user_id in self._user_sessions:
            self._user_sessions[session.user_id].discard(session.session_id)

        if session.device_id and session.device_id in self._device_sessions:
            self._device_sessions[session.device_id].discard(session.session_id)


# Import Tuple for type hints
from typing import Tuple


# Default session manager instance
default_session_manager = SessionManager()


def create_session(
    user_id: UUID,
    tenant_id: Optional[UUID] = None,
    **kwargs,
) -> SessionData:
    """Create session using default manager."""
    return default_session_manager.create_session(user_id, tenant_id, **kwargs)


def validate_session(session_id: str) -> Tuple[bool, Optional[SessionData], Optional[str]]:
    """Validate session using default manager."""
    return default_session_manager.validate_session(session_id)


__all__ = [
    "SessionConfig",
    "SessionData",
    "SessionManager",
    "SessionStatus",
    "create_session",
    "validate_session",
]
