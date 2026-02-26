"""
Authentication Dependencies
FastAPI dependencies for JWT validation and user authentication
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.shared.security import decode_token
from app.modules.auth.models import User
from app.modules.auth.service import AuthService

# HTTP Bearer token scheme
security = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Get current user from JWT token (optional)
    Returns None if no token or invalid token
    """
    if not credentials:
        return None

    token = credentials.credentials
    payload = decode_token(token)

    if not payload:
        return None

    # Check token type
    if payload.get("type") != "access":
        return None

    # Get user ID from token
    user_id = payload.get("sub")
    if not user_id:
        return None

    # Get user
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(int(user_id))

    if not user or not user.is_active:
        return None

    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token (required)
    Raises 401 if no token or invalid token
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check token type
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user ID from token
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(int(user_id))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current superuser (required)
    Raises 403 if user is not a superuser
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    return current_user


class RequirePermission:
    """
    Dependency factory for requiring specific permissions
    Usage:
        @router.get("/protected",
                    dependencies=[Depends(RequirePermission("products.create"))])
    """

    def __init__(self, permission_name: str):
        self.permission_name = permission_name

    async def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> User:
        """Check if user has required permission"""
        # Superusers have all permissions
        if current_user.is_superuser:
            return current_user

        # Check user permissions
        auth_service = AuthService(db)
        has_permission = await current_user.has_permission(self.permission_name)

        if not has_permission:
            # Load permissions to check
            permissions = await auth_service.get_user_permissions(current_user.id)
            permission_names = [p.name for p in permissions]

            if self.permission_name not in permission_names:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{self.permission_name}' required"
                )

        return current_user


class RequireRole:
    """
    Dependency factory for requiring specific roles
    Usage:
        @router.get("/admin",
                    dependencies=[Depends(RequireRole("admin"))])
    """

    def __init__(self, role_name: str):
        self.role_name = role_name

    async def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> User:
        """Check if user has required role"""
        # Superusers have all roles
        if current_user.is_superuser:
            return current_user

        # Check user roles
        auth_service = AuthService(db)
        roles = await auth_service.get_user_roles(current_user.id)
        role_names = [r.name for r in roles]

        if self.role_name not in role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role_name}' required"
            )

        return current_user
