"""
Security utilities for SmartBiz v2
JWT handling, password hashing, tenant isolation
"""
from datetime import datetime, timedelta
from typing import Any

from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(subject: str | Any, expires_delta: timedelta | None = None) -> str:
    """Create JWT access token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: str | Any) -> str:
    """Create JWT refresh token"""
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    expire = datetime.utcnow() + expires_delta

    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> dict[str, Any]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.JWTError:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


class TenantContext:
    """Context manager for tenant isolation"""

    def __init__(self, tenant_id: int):
        self.tenant_id = tenant_id

    def __enter__(self):
        """Set tenant context for database queries"""
        # This will be used with Row-Level Security
        set_tenant_context(self.tenant_id)
        return self

    def __exit__(self, *args):
        """Clear tenant context"""
        clear_tenant_context()


# Tenant context management (will be implemented with database session)
_tenant_context: int | None = None


def set_tenant_context(tenant_id: int) -> None:
    """Set current tenant ID for Row-Level Security"""
    global _tenant_context
    _tenant_context = tenant_id


def get_tenant_context() -> int | None:
    """Get current tenant ID"""
    return _tenant_context


def clear_tenant_context() -> None:
    """Clear tenant context"""
    global _tenant_context
    _tenant_context = None
