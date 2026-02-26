"""
Security Package

Comprehensive security utilities for authentication, authorization,
and data protection.
"""

# Core auth functions (from original security.py)
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
import secrets

from app.shared.config import settings

# Password hashing context
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return _pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.access_token_expire_minutes
        )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a JWT refresh token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            days=settings.refresh_token_expire_days
        )
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token."""
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None


def generate_reset_token() -> str:
    """Generate a secure random token for password reset."""
    return secrets.token_urlsafe(32)


def validate_password_strength(password: str) -> tuple:
    """Validate password strength against configured requirements."""
    errors = []
    if len(password) < settings.password_min_length:
        errors.append(f"Password must be at least {settings.password_min_length} characters")
    if settings.password_require_uppercase and not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")
    if settings.password_require_lowercase and not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")
    if settings.password_require_digit and not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit")
    if settings.password_require_special:
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not any(c in special_chars for c in password):
            errors.append("Password must contain at least one special character")
    return len(errors) == 0, errors


def sanitize_string(input_string: str, max_length: int = 255) -> str:
    """Sanitize a string input to prevent injection attacks."""
    if not input_string:
        return ""
    sanitized = input_string.replace("\x00", "").strip()
    return sanitized[:max_length] if len(sanitized) > max_length else sanitized


# Advanced security modules
from app.shared.security.audit_logger import (
    AuditEvent,
    AuditEventType,
    AuditLogger,
    AuditSeverity,
    log_audit_event,
)
from app.shared.security.encryption import (
    AsymmetricEncryption,
    DataEncryption,
    EncryptionAlgorithm,
    EncryptionConfig,
    KeyManager,
    SymmetricEncryption,
    decrypt_value,
    encrypt_value,
)
from app.shared.security.password_policy import (
    COMMON_PASSWORDS,
    PasswordPolicy,
    PasswordStrength,
    PasswordValidator,
    validate_password,
)
from app.shared.security.session_manager import (
    SessionConfig,
    SessionData,
    SessionManager,
    SessionStatus,
    create_session,
    validate_session,
)

__all__ = [
    # Core auth functions
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "generate_reset_token",
    "validate_password_strength",
    "sanitize_string",
    # Audit logging
    "AuditEvent",
    "AuditEventType",
    "AuditLogger",
    "AuditSeverity",
    "log_audit_event",
    # Encryption
    "AsymmetricEncryption",
    "DataEncryption",
    "EncryptionAlgorithm",
    "EncryptionConfig",
    "KeyManager",
    "SymmetricEncryption",
    "decrypt_value",
    "encrypt_value",
    # Password policy
    "COMMON_PASSWORDS",
    "PasswordPolicy",
    "PasswordStrength",
    "PasswordValidator",
    "validate_password",
    # Session management
    "SessionConfig",
    "SessionData",
    "SessionManager",
    "SessionStatus",
    "create_session",
    "validate_session",
]
