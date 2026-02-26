"""
Authentication Service
Business logic for user authentication and management
"""

from typing import Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User, Role, Permission
from app.modules.auth.schemas import (
    UserCreate, UserUpdate, LoginRequest,
    ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest
)
from app.shared.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, generate_reset_token, validate_password_strength
)
from app.shared.config import settings


class AuthService:
    """Authentication service for user management and authentication"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user(self, user_data: UserCreate, tenant_id: int) -> User:
        """
        Create a new user

        Args:
            user_data: User creation data
            tenant_id: Tenant ID for the user's organization

        Returns:
            Created user object

        Raises:
            ValueError: If email already exists
        """
        # Check if email already exists
        existing_user = await self.get_user_by_email(user_data.email)
        if existing_user:
            raise ValueError("A user with this email already exists")

        # Hash password
        password_hash = hash_password(user_data.password)

        # Create user object
        user = User(
            email=user_data.email,
            phone=user_data.phone,
            password_hash=password_hash,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            is_verified=False,  # Require email verification
        )

        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def authenticate_user(self, login_data: LoginRequest) -> Tuple[Optional[User], Optional[str]]:
        """
        Authenticate user with email and password

        Args:
            login_data: Login credentials

        Returns:
            Tuple of (user object or None, error message or None)
        """
        user = await self.get_user_by_email(login_data.email)

        if not user:
            return None, "Invalid email or password"

        # Check if account is locked
        if user.locked_until and user.locked_until > datetime.utcnow():
            return None, f"Account is locked. Try again after {user.locked_until.strftime('%Y-%m-%d %H:%M:%S')}"

        # Check if user is active
        if not user.is_active:
            return None, "Account is disabled"

        # Verify password
        if not verify_password(login_data.password, user.password_hash):
            # Increment failed login attempts
            user.failed_login_attempts += 1

            # Lock account if max attempts reached
            if user.failed_login_attempts >= settings.max_login_attempts:
                lockout_time = timedelta(minutes=settings.account_lockout_minutes)
                user.locked_until = datetime.utcnow() + lockout_time

            await self.db.commit()
            return None, "Invalid email or password"

        # Reset failed login attempts on successful login
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.utcnow()
        user.login_count += 1

        await self.db.commit()
        await self.db.refresh(user)

        return user, None

    async def login(self, login_data: LoginRequest) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
        """
        Login user and generate tokens

        Args:
            login_data: Login credentials

        Returns:
            Tuple of (access_token, refresh_token, error_message, user_id)
        """
        user, error = await self.authenticate_user(login_data)

        if error:
            return None, None, error, None

        # Create tokens
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "is_superuser": user.is_superuser
        }

        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        return access_token, refresh_token, None, str(user.id)

    async def refresh_tokens(self, refresh_token: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Refresh access token using refresh token

        Args:
            refresh_token: Valid refresh token

        Returns:
            Tuple of (new_access_token, new_refresh_token, error_message)
        """
        # Decode refresh token
        payload = decode_token(refresh_token)

        if not payload:
            return None, None, "Invalid or expired refresh token"

        # Check token type
        if payload.get("type") != "refresh":
            return None, None, "Invalid token type"

        # Get user ID from token
        user_id = payload.get("sub")
        if not user_id:
            return None, None, "Invalid token payload"

        # Verify user still exists and is active
        user = await self.get_user_by_id(int(user_id))
        if not user or not user.is_active:
            return None, None, "User not found or inactive"

        # Generate new tokens
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "is_superuser": user.is_superuser
        }

        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)

        return new_access_token, new_refresh_token, None

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_user_by_phone(self, phone: str) -> Optional[User]:
        """Get user by phone"""
        result = await self.db.execute(
            select(User).where(User.phone == phone)
        )
        return result.scalar_one_or_none()

    async def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """
        Update user profile

        Args:
            user_id: User ID to update
            user_data: Update data

        Returns:
            Updated user or None if not found
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return None

        # Update fields
        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def change_password(
        self,
        user_id: int,
        password_data: ChangePasswordRequest
    ) -> Tuple[bool, Optional[str]]:
        """
        Change user password

        Args:
            user_id: User ID
            password_data: Old and new password

        Returns:
            Tuple of (success, error_message)
        """
        user = await self.get_user_by_id(user_id)

        if not user:
            return False, "User not found"

        # Verify old password
        if not verify_password(password_data.old_password, user.password_hash):
            return False, "Current password is incorrect"

        # Validate new password
        is_valid, errors = validate_password_strength(password_data.new_password)
        if not is_valid:
            return False, f"New password validation failed: {', '.join(errors)}"

        # Update password
        user.password_hash = hash_password(password_data.new_password)
        await self.db.commit()

        return True, None

    async def initiate_password_reset(
        self,
        reset_data: ForgotPasswordRequest
    ) -> Tuple[bool, Optional[str], Optional[User]]:
        """
        Initiate password reset process

        Args:
            reset_data: Email for password reset

        Returns:
            Tuple of (success, error_message, user)
        """
        user = await self.get_user_by_email(reset_data.email)

        if not user:
            # Don't reveal if email exists or not
            return True, None, None

        # Generate reset token
        reset_token = generate_reset_token()
        user.password_reset_token = reset_token
        user.password_reset_expires_at = datetime.utcnow() + timedelta(hours=1)  # Token valid for 1 hour

        await self.db.commit()

        return True, None, user

    async def reset_password(
        self,
        reset_data: ResetPasswordRequest
    ) -> Tuple[bool, Optional[str]]:
        """
        Reset password with token

        Args:
            reset_data: Token and new password

        Returns:
            Tuple of (success, error_message)
        """
        # Find user with reset token
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.password_reset_token == reset_data.token,
                    User.password_reset_expires_at > datetime.utcnow()
                )
            )
        )
        user = result.scalar_one_or_none()

        if not user:
            return False, "Invalid or expired reset token"

        # Validate new password
        is_valid, errors = validate_password_strength(reset_data.new_password)
        if not is_valid:
            return False, f"Password validation failed: {', '.join(errors)}"

        # Update password and clear reset token
        user.password_hash = hash_password(reset_data.new_password)
        user.password_reset_token = None
        user.password_reset_expires_at = None
        user.failed_login_attempts = 0  # Reset failed attempts
        user.locked_until = None  # Unlock account

        await self.db.commit()

        return True, None

    async def verify_email(self, token: str) -> Tuple[bool, Optional[str]]:
        """
        Verify user email with token

        Args:
            token: Email verification token

        Returns:
            Tuple of (success, error_message)
        """
        # Find user with verification token
        result = await self.db.execute(
            select(User).where(User.verification_token == token)
        )
        user = result.scalar_one_or_none()

        if not user:
            return False, "Invalid verification token"

        # Mark user as verified
        user.is_verified = True
        user.verified_at = datetime.utcnow()
        user.verification_token = None

        await self.db.commit()

        return True, None

    async def assign_role_to_user(
        self,
        user_id: int,
        role_id: int
    ) -> Tuple[bool, Optional[str]]:
        """
        Assign a role to a user

        Args:
            user_id: User ID
            role_id: Role ID

        Returns:
            Tuple of (success, error_message)
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"

        result = await self.db.execute(
            select(Role).where(Role.id == role_id)
        )
        role = result.scalar_one_or_none()

        if not role:
            return False, "Role not found"

        # Check if user already has this role
        if role in user.roles:
            return False, "User already has this role"

        user.roles.append(role)
        await self.db.commit()

        return True, None

    async def remove_role_from_user(
        self,
        user_id: int,
        role_id: int
    ) -> Tuple[bool, Optional[str]]:
        """
        Remove a role from a user

        Args:
            user_id: User ID
            role_id: Role ID

        Returns:
            Tuple of (success, error_message)
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"

        result = await self.db.execute(
            select(Role).where(Role.id == role_id)
        )
        role = result.scalar_one_or_none()

        if not role:
            return False, "Role not found"

        # Check if user has this role
        if role not in user.roles:
            return False, "User does not have this role"

        # Prevent removing role if it's a system role and user only has this role
        if role.is_system_role and len(user.roles) == 1:
            return False, "Cannot remove the last system role from user"

        user.roles.remove(role)
        await self.db.commit()

        return True, None

    async def get_user_roles(self, user_id: int) -> list[Role]:
        """Get all roles for a user"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return []

        # Load roles if not already loaded
        if not user.roles:
            await self.db.refresh(user, ['roles'])

        return user.roles

    async def get_user_permissions(self, user_id: int) -> list[Permission]:
        """Get all permissions for a user (through roles)"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return []

        # Load roles with permissions
        result = await self.db.execute(
            select(Role)
            .join(Role.users)
            .where(User.id == user_id)
        )
        roles = result.scalars().all()

        # Collect all permissions
        permissions = set()
        for role in roles:
            if role.permissions:
                permissions.update(role.permissions)

        return list(permissions)
