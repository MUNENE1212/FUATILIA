"""
Authentication and Authorization Models
Users, Roles, and Permissions with RBAC
"""

from sqlalchemy import Integer, Text, Column, String, Boolean, DateTime, ForeignKey, Table, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

from app.shared.base_model import BaseModel
from app.shared.database import Base

# Import for type hints in relationships (lazy import to avoid circular dependency)
import typing
if typing.TYPE_CHECKING:
    from app.modules.tenant.models import Organization


# Many-to-Many relationship tables
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow, nullable=False),
)

role_permissions = Table(
    'role_permissions',
    Base.metadata,
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow, nullable=False),
)

user_organizations = Table(
    'user_organizations',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('organization_id', Integer, ForeignKey('organizations.id', ondelete='CASCADE'), primary_key=True),
    Column('is_default', Boolean, default=False, nullable=False),  # User's default organization
    Column('created_at', DateTime, default=datetime.utcnow, nullable=False),
    # Ensure each user-org combination is unique
    UniqueConstraint('user_id', 'organization_id', name='uq_user_organization'),
)


class User(Base, BaseModel):
    """
    User model with authentication and profile information
    """

    __tablename__ = "users"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Authentication
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(50), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)

    # Profile
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    avatar_url = Column(String(500), nullable=True)

    # Account Status
    is_verified = Column(Boolean, default=False, nullable=False)  # Email verification
    is_superuser = Column(Boolean, default=False, nullable=False)  # System admin

    # Security
    last_login_at = Column(DateTime, nullable=True)
    login_count = Column(Integer, default=0, nullable=False)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)  # Account lockout

    # Password Reset
    password_reset_token = Column(String(255), unique=True, nullable=True)
    password_reset_expires_at = Column(DateTime, nullable=True)

    # Email Verification
    verification_token = Column(String(255), unique=True, nullable=True)
    verified_at = Column(DateTime, nullable=True)

    # 2FA (Phase 2)
    two_factor_enabled = Column(Boolean, default=False, nullable=False)
    two_factor_secret = Column(String(255), nullable=True)

    # Preferences
    timezone = Column(String(50), default="UTC", nullable=False)
    language = Column(String(10), default="en", nullable=False)  # ISO 639-1 language code
    currency = Column(String(3), default="USD", nullable=False)  # ISO 4217 currency code

    # Relationships
    roles = relationship("Role", secondary=user_roles, back_populates="users", cascade="all, delete")
    # Temporarily commented out organization relationships due to circular dependency
    # TODO: Fix by using proper model initialization or removing back_populates
    # organizations = relationship("Organization", secondary=user_organizations, back_populates="users")
    # default_organization = relationship(
    #     "Organization",
    #     secondary=user_organizations,
    #     primaryjoin="and_(User.id == user_organizations.c.user_id, user_organizations.c.is_default == True)",
    #     viewonly=True
    # )

    @property
    def full_name(self) -> str:
        """Get user's full name"""
        return f"{self.first_name} {self.last_name}"

    def has_role(self, role_name: str) -> bool:
        """Check if user has a specific role"""
        return any(role.name == role_name for role in self.roles)

    def has_permission(self, permission_name: str) -> bool:
        """Check if user has a specific permission (through roles)"""
        for role in self.roles:
            for permission in role.permissions:
                if permission.name == permission_name:
                    return True
        return False

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', full_name='{self.full_name}')>"


class Role(Base, BaseModel):
    """
    Role model for RBAC
    Roles group permissions together
    """

    __tablename__ = "roles"

    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    is_system_role = Column(Boolean, default=False, nullable=False)  # System roles cannot be deleted

    # Relationships
    users = relationship("User", secondary=user_roles, back_populates="roles")
    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles")

    def __repr__(self):
        return f"<Role(id={self.id}, name='{self.name}')>"


class Permission(Base, BaseModel):
    """
    Permission model for RBAC
    Permissions represent specific actions/resources
    """

    __tablename__ = "permissions"

    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    resource = Column(String(100), nullable=False, index=True)  # e.g., "products", "sales"
    action = Column(String(50), nullable=False, index=True)  # e.g., "create", "read", "update", "delete"

    # Relationships
    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")

    def __repr__(self):
        return f"<Permission(id={self.id}, name='{self.name}', resource='{self.resource}', action='{self.action}')>"
