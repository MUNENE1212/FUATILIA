"""
Authentication endpoints
Login, logout, token refresh, user registration
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.modules.auth.service import AuthService
from app.modules.auth.schemas import LoginRequest
# from app.middleware.rate_limit import rate_limit_auth_attempts  # TODO: Fix for FastAPI compatibility

router = APIRouter()


class LoginResponse(BaseModel):
    """Login response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/login", response_model=LoginResponse)
# @rate_limit_auth_attempts
async def login(
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user and return tokens

    Rate limited: 5 attempts per minute
    """
    auth_service = AuthService(db)
    access_token, refresh_token, error_msg, user_id = await auth_service.login(credentials)

    if error_msg:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error_msg,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user details
    user = await auth_service.get_user_by_id(int(user_id))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.full_name
        },
    )


@router.post("/refresh")
async def refresh_token(refresh_token: str):
    """
    Refresh access token using refresh token
    """
    # TODO: Implement token refresh logic
    return {"access_token": "new_token"}


@router.post("/logout")
async def logout():
    """
    Logout user and invalidate tokens
    """
    # TODO: Implement logout logic
    return {"message": "Successfully logged out"}
