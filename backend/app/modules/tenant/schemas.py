"""
Tenant and Organization Schemas
Pydantic models for request/response validation
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator


# ============== Tenant Schemas ==============

class TenantBase(BaseModel):
    """Base tenant schema"""
    name: str = Field(..., min_length=2, max_length=255)
    slug: str = Field(..., min_length=2, max_length=100)


class TenantCreate(TenantBase):
    """Schema for creating a tenant"""
    domain: Optional[str] = Field(None, max_length=255)
    plan: str = Field("free", max_length=50)


class TenantUpdate(BaseModel):
    """Schema for updating a tenant"""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    domain: Optional[str] = Field(None, max_length=255)
    plan: Optional[str] = Field(None, max_length=50)
    subscription_status: Optional[str] = Field(None, max_length=50)


class TenantResponse(TenantBase):
    """Schema for tenant response"""
    id: int
    domain: Optional[str] = None
    plan: str
    subscription_status: str
    trial_ends_at: Optional[datetime] = None
    subscription_ends_at: Optional[datetime] = None
    max_users: int
    max_storage_gb: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Organization Schemas ==============

class OrganizationBase(BaseModel):
    """Base organization schema"""
    name: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=2, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)


class OrganizationCreate(OrganizationBase):
    """Schema for creating an organization"""
    tenant_id: int = Field(..., description="Tenant ID this organization belongs to")
    tax_id: Optional[str] = Field(None, max_length=100)
    business_type: Optional[str] = Field(None, max_length=100)
    currency: str = Field("USD", min_length=3, max_length=3)
    timezone: str = Field("UTC", max_length=50)
    date_format: str = Field("YYYY-MM-DD", max_length=20)
    fiscal_year_start: int = Field(1, ge=1, le=12)
    fiscal_year_end: int = Field(12, ge=1, le=12)

    @validator('fiscal_year_end')
    def validate_fiscal_year(cls, v, values):
        """Ensure fiscal year end is after or equal to start"""
        if 'fiscal_year_start' in values and v < values['fiscal_year_start']:
            raise ValueError('fiscal_year_end must be greater than or equal to fiscal_year_start')
        return v


class OrganizationUpdate(BaseModel):
    """Schema for updating an organization"""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    code: Optional[str] = Field(None, min_length=2, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    tax_id: Optional[str] = Field(None, max_length=100)
    business_type: Optional[str] = Field(None, max_length=100)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    timezone: Optional[str] = Field(None, max_length=50)
    date_format: Optional[str] = Field(None, max_length=20)
    fiscal_year_start: Optional[int] = Field(None, ge=1, le=12)
    fiscal_year_end: Optional[int] = Field(None, ge=1, le=12)

    @validator('fiscal_year_end')
    def validate_fiscal_year(cls, v, values):
        """Ensure fiscal year end is after or equal to start"""
        if 'fiscal_year_start' in values and values['fiscal_year_start'] is not None:
            if v is not None and v < values['fiscal_year_start']:
                raise ValueError('fiscal_year_end must be greater than or equal to fiscal_year_start')
        return v


class OrganizationResponse(OrganizationBase):
    """Schema for organization response"""
    id: int
    tenant_id: int
    tax_id: Optional[str] = None
    business_type: Optional[str] = None
    currency: str
    timezone: str
    date_format: str
    fiscal_year_start: int
    fiscal_year_end: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Organization Switching ==============

class SetDefaultOrganizationRequest(BaseModel):
    """Schema for setting default organization"""
    organization_id: int


class SetDefaultOrganizationResponse(BaseModel):
    """Schema for default organization response"""
    success: bool
    message: str
    default_organization: OrganizationResponse
