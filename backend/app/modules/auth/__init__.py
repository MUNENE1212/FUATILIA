"""
Authentication Module
Handles user authentication, authorization, and profile management
"""

from app.modules.auth.models import User, Role, Permission
from app.modules.auth.schemas import *
from app.modules.auth.service import AuthService
from app.modules.auth.dependencies import (
    get_current_user,
    get_current_user_optional,
    get_current_superuser,
    RequirePermission,
    RequireRole
)
from app.modules.auth.router import router as auth_router

__all__ = [
    # Models
    "User",
    "Role",
    "Permission",

    # Service
    "AuthService",

    # Dependencies
    "get_current_user",
    "get_current_user_optional",
    "get_current_superuser",
    "RequirePermission",
    "RequireRole",

    # Router
    "auth_router",
]
