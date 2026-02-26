"""
Tenant and Organization Models
Multi-tenancy support for SaaS architecture
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import relationship
from datetime import datetime

from app.shared.base_model import BaseModel
from app.shared.database import Base


class Tenant(Base, BaseModel):
    """
    Tenant model for multi-tenancy
    Each tenant represents a separate customer/organization
    """

    __tablename__ = "tenants"

    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    domain = Column(String(255), unique=True, nullable=True, index=True)  # Custom domain (optional)

    # Tenant settings (stored as JSON)
    settings = Column(Text, nullable=True)  # JSON string with tenant preferences

    # Subscription/Billing
    plan = Column(String(50), default="free", nullable=False)  # free, pro, enterprise
    subscription_status = Column(String(50), default="active", nullable=False)  # active, suspended, cancelled
    trial_ends_at = Column(DateTime, nullable=True)
    subscription_ends_at = Column(DateTime, nullable=True)

    # Tenant limits
    max_users = Column(Integer, default=5, nullable=False)
    max_storage_gb = Column(Integer, default=10, nullable=False)

    # Relationships
    organizations = relationship("Organization", back_populates="tenant", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Tenant(id={self.id}, name='{self.name}', slug='{self.slug}')>"


class Organization(Base, BaseModel):
    """
    Organization model
    A tenant can have multiple organizations (e.g., different branches or departments)
    """

    __tablename__ = "organizations"

    # Foreign Keys
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Organization Details
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)  # Unique organization code within tenant
    address = Column(Text, nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)

    # Business Details
    tax_id = Column(String(100), nullable=True)  # VAT/Tax number
    business_type = Column(String(100), nullable=True)  # Retail, Wholesale, Service, etc.

    # Organization Settings
    currency = Column(String(3), default="USD", nullable=False)  # ISO 4217 currency code
    timezone = Column(String(50), default="UTC", nullable=False)
    date_format = Column(String(20), default="YYYY-MM-DD", nullable=False)

    # Fiscal Year Settings
    fiscal_year_start = Column(Integer, default=1, nullable=False)  # Month (1-12)
    fiscal_year_end = Column(Integer, default=12, nullable=False)  # Month (1-12)

    # Relationships
    tenant = relationship("Tenant", back_populates="organizations")
    # Temporarily removed back_populates due to circular dependency
    users = relationship("User", secondary="user_organizations")  # back_populates removed

    def __repr__(self):
        return f"<Organization(id={self.id}, name='{self.name}', tenant_id={self.tenant_id})>"
