"""
Authentication Schemas
Pydantic models for request/response validation
"""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, validator


# ============== Base Schemas ==============

class UserBase(BaseModel):
    """Base user schema with common fields"""
    email: EmailStr
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)


class UserCreate(UserBase):
    """Schema for user registration"""
    password: str = Field(..., min_length=8, max_length=100)
    organization_name: Optional[str] = Field(None, max_length=255)  # For creating first org

    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        from app.shared.security import validate_password_strength
        is_valid, errors = validate_password_strength(v)
        if not is_valid:
            raise ValueError(f"Password validation failed: {', '.join(errors)}")
        return v


class UserUpdate(BaseModel):
    """Schema for updating user profile"""
    first_name: Optional[str] = Field(None, min_length=2, max_length=100)
    last_name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    avatar_url: Optional[str] = Field(None, max_length=500)
    timezone: Optional[str] = Field("UTC", max_length=50)
    language: Optional[str] = Field("en", max_length=10)
    currency: Optional[str] = Field("USD", min_length=3, max_length=3)


class UserResponse(UserBase):
    """Schema for user response"""
    id: int
    full_name: str
    avatar_url: Optional[str] = None
    is_verified: bool
    is_superuser: bool
    is_active: bool
    timezone: str
    language: str
    currency: str
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None
    roles: List[str] = []  # Role names
    organizations: List[int] = []  # Organization IDs
    default_organization_id: Optional[int] = None

    class Config:
        from_attributes = True


# ============== Authentication Schemas ==============

class LoginRequest(BaseModel):
    """Schema for login request"""
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Schema for login response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # Seconds until access token expires
    user: UserResponse


class TokenRefreshRequest(BaseModel):
    """Schema for token refresh request"""
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    """Schema for token refresh response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class ForgotPasswordRequest(BaseModel):
    """Schema for forgot password request"""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Schema for reset password request"""
    token: str
    new_password: str = Field(..., min_length=8, max_length=100)

    @validator('new_password')
    def validate_password(cls, v):
        """Validate password strength"""
        from app.shared.security import validate_password_strength
        is_valid, errors = validate_password_strength(v)
        if not is_valid:
            raise ValueError(f"Password validation failed: {', '.join(errors)}")
        return v


class ChangePasswordRequest(BaseModel):
    """Schema for change password request"""
    old_password: str
    new_password: str = Field(..., min_length=8, max_length=100)

    @validator('new_password')
    def validate_password(cls, v):
        """Validate password strength"""
        from app.shared.security import validate_password_strength
        is_valid, errors = validate_password_strength(v)
        if is_valid:
            return v
        raise ValueError(f"Password validation failed: {', '.join(errors)}")


class VerifyEmailRequest(BaseModel):
    """Schema for email verification request"""
    token: str


# ============== Role & Permission Schemas ==============

class RoleBase(BaseModel):
    """Base role schema"""
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None


class RoleCreate(RoleBase):
    """Schema for creating a role"""
    permission_ids: List[int] = []  # Permissions to assign to the role


class RoleUpdate(BaseModel):
    """Schema for updating a role"""
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    permission_ids: Optional[List[int]] = None


class RoleResponse(RoleBase):
    """Schema for role response"""
    id: int
    is_active: bool
    is_system_role: bool
    created_at: datetime
    updated_at: datetime
    permissions: List[int] = []  # Permission IDs
    user_count: int = 0  # Number of users with this role

    class Config:
        from_attributes = True


class PermissionBase(BaseModel):
    """Base permission schema"""
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    resource: str = Field(..., min_length=2, max_length=100)
    action: str = Field(..., min_length=2, max_length=50)


class PermissionCreate(PermissionBase):
    """Schema for creating a permission"""
    pass


class PermissionUpdate(BaseModel):
    """Schema for updating a permission"""
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    resource: Optional[str] = Field(None, min_length=2, max_length=100)
    action: Optional[str] = Field(None, min_length=2, max_length=50)


class PermissionResponse(PermissionBase):
    """Schema for permission response"""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Assign Role to User ==============

class AssignRoleRequest(BaseModel):
    """Schema for assigning role to user"""
    role_ids: List[int] = Field(..., min_items=1)


class AssignRoleResponse(BaseModel):
    """Schema for role assignment response"""
    success: bool
    message: str
    user_id: int
    assigned_roles: List[RoleResponse]
