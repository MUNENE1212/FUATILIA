"""
Shared utilities and common code
"""

from app.shared.config import settings
from app.shared.database import Base, get_db, engine, AsyncSessionLocal
from app.shared.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_reset_token,
    validate_password_strength,
    sanitize_string
)
from app.shared.schemas import (
    ApiResponse,
    ErrorDetail,
    PaginationParams,
    PaginatedResponse,
    PaginationMeta,
    TimestampsMixin,
    IdResponse
)

__all__ = [
    # Config
    "settings",

    # Database
    "Base",
    "get_db",
    "engine",
    "AsyncSessionLocal",

    # Security
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "generate_reset_token",
    "validate_password_strength",
    "sanitize_string",

    # Schemas
    "ApiResponse",
    "ErrorDetail",
    "PaginationParams",
    "PaginatedResponse",
    "PaginationMeta",
    "TimestampsMixin",
    "IdResponse",
]
