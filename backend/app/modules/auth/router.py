"""
Authentication Router
API endpoints for user authentication and management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.shared.config import settings
from app.shared.schemas import ApiResponse
from app.modules.auth.schemas import (
    UserCreate, UserResponse, UserUpdate,
    LoginRequest, LoginResponse,
    TokenRefreshRequest, TokenRefreshResponse,
    ForgotPasswordRequest, ResetPasswordRequest,
    ChangePasswordRequest, VerifyEmailRequest
)
from app.modules.auth.service import AuthService
from app.modules.auth.dependencies import get_current_user, get_current_user_optional
from app.modules.auth.models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user

    Creates a new user account and sends a verification email.
    The user will need to verify their email before logging in.
    """
    try:
        auth_service = AuthService(db)

        # For now, we'll use tenant_id = 1 (this will be improved with proper tenant onboarding)
        # TODO: Implement proper tenant creation/selection during registration
        tenant_id = 1

        user = await auth_service.create_user(user_data, tenant_id)

        # Generate verification token
        from app.shared.security import generate_reset_token
        verification_token = generate_reset_token()
        user.verification_token = verification_token
        await db.commit()

        # TODO: Send verification email with token
        # For now, just log it
        print(f"Verification token for {user.email}: {verification_token}")

        return ApiResponse(
            success=True,
            message="Registration successful. Please check your email to verify your account.",
            data={
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "is_verified": user.is_verified
                }
            }
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during registration: {str(e)}"
        )


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Login user with email and password

    Returns JWT access and refresh tokens.
    Access tokens expire in 15 minutes.
    Refresh tokens expire in 7 days.
    """
    auth_service = AuthService(db)

    access_token, refresh_token, error, user_id = await auth_service.login(login_data)

    if error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error,
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Get user details
    user = await auth_service.get_user_by_id(int(user_id))

    return ApiResponse(
        success=True,
        message="Login successful",
        data=LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse(
                id=user.id,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                full_name=user.full_name,
                avatar_url=user.avatar_url,
                is_verified=user.is_verified,
                is_superuser=user.is_superuser,
                is_active=user.is_active,
                timezone=user.timezone,
                language=user.language,
                currency=user.currency,
                created_at=user.created_at,
                updated_at=user.updated_at,
                last_login_at=user.last_login_at,
                roles=[r.name for r in user.roles] if user.roles else [],
                organizations=[org.id for org in user.organizations] if user.organizations else [],
                default_organization_id=user.default_organization.id if user.default_organization else None
            )
        )
    )


@router.post("/refresh", response_model=ApiResponse[TokenRefreshResponse])
async def refresh_token(
    refresh_data: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token

    Returns new access and refresh tokens.
    """
    auth_service = AuthService(db)

    access_token, refresh_token, error = await auth_service.refresh_tokens(refresh_data.refresh_token)

    if error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error
        )

    return ApiResponse(
        success=True,
        message="Token refreshed successfully",
        data=TokenRefreshResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60
        )
    )


@router.get("/me", response_model=ApiResponse[UserResponse])
async def get_current_user(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user

    Returns the currently authenticated user's profile.
    """
    return ApiResponse(
        success=True,
        message="User profile retrieved successfully",
        data=UserResponse(
            id=current_user.id,
            email=current_user.email,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            phone=current_user.phone,
            full_name=current_user.full_name,
            avatar_url=current_user.avatar_url,
            is_verified=current_user.is_verified,
            is_superuser=current_user.is_superuser,
            is_active=current_user.is_active,
            timezone=current_user.timezone,
            language=current_user.language,
            currency=current_user.currency,
            created_at=current_user.created_at,
            updated_at=current_user.updated_at,
            last_login_at=current_user.last_login_at,
            roles=[r.name for r in current_user.roles] if current_user.roles else [],
            organizations=[org.id for org in current_user.organizations] if current_user.organizations else [],
            default_organization_id=current_user.default_organization.id if current_user.default_organization else None
        )
    )


@router.patch("/me", response_model=ApiResponse[UserResponse])
async def update_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user's profile

    Allows users to update their profile information.
    """
    auth_service = AuthService(db)

    updated_user = await auth_service.update_user(current_user.id, user_data)

    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return ApiResponse(
        success=True,
        message="Profile updated successfully",
        data=UserResponse(
            id=updated_user.id,
            email=updated_user.email,
            first_name=updated_user.first_name,
            last_name=updated_user.last_name,
            phone=updated_user.phone,
            full_name=updated_user.full_name,
            avatar_url=updated_user.avatar_url,
            is_verified=updated_user.is_verified,
            is_superuser=updated_user.is_superuser,
            is_active=updated_user.is_active,
            timezone=updated_user.timezone,
            language=updated_user.language,
            currency=updated_user.currency,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at,
            last_login_at=updated_user.last_login_at,
            roles=[r.name for r in updated_user.roles] if updated_user.roles else [],
            organizations=[org.id for org in updated_user.organizations] if updated_user.organizations else [],
            default_organization_id=updated_user.default_organization.id if updated_user.default_organization else None
        )
    )


@router.post("/change-password", response_model=ApiResponse)
async def change_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change current user's password

    Requires the user's current password for security.
    """
    auth_service = AuthService(db)

    success, error = await auth_service.change_password(current_user.id, password_data)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    return ApiResponse(
        success=True,
        message="Password changed successfully"
    )


@router.post("/forgot-password", response_model=ApiResponse)
async def forgot_password(
    reset_data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Initiate password reset

    Sends a password reset email with a reset token.
    The token is valid for 1 hour.
    """
    auth_service = AuthService(db)

    success, error, user = await auth_service.initiate_password_reset(reset_data)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    # TODO: Send password reset email with token
    # For now, just log it (in production, never log tokens!)
    if user:
        print(f"Password reset token for {user.email}: {user.password_reset_token}")

    # Always return success to prevent email enumeration
    return ApiResponse(
        success=True,
        message="If an account with this email exists, a password reset link has been sent."
    )


@router.post("/reset-password", response_model=ApiResponse)
async def reset_password(
    reset_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Reset password with token

    Resets the user's password using a valid reset token.
    """
    auth_service = AuthService(db)

    success, error = await auth_service.reset_password(reset_data)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    return ApiResponse(
        success=True,
        message="Password reset successfully. You can now login with your new password."
    )


@router.post("/verify-email", response_model=ApiResponse)
async def verify_email(
    verification_data: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user email

    Verifies the user's email using the verification token sent during registration.
    """
    auth_service = AuthService(db)

    success, error = await auth_service.verify_email(verification_data.token)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    return ApiResponse(
        success=True,
        message="Email verified successfully. You can now login."
    )


@router.post("/logout", response_model=ApiResponse)
async def logout():
    """
    Logout user

    Note: JWT tokens are stateless. To implement logout, you can:
    1. Client-side: Delete the tokens
    2. Server-side: Maintain a blacklist of revoked tokens (requires Redis)
    For now, this is a placeholder for future token blacklisting.
    """
    # TODO: Implement token blacklisting with Redis
    return ApiResponse(
        success=True,
        message="Logout successful. Please delete your tokens on the client side."
    )
