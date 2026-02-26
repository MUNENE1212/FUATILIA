"""
Tenant Module
Handles multi-tenancy, organizations, and tenant management
"""

from app.modules.tenant.models import Tenant, Organization
from app.modules.tenant.schemas import *
from app.modules.tenant.service import TenantService, OrganizationService
from app.modules.tenant.middleware import get_current_tenant, get_current_organization
from app.modules.tenant.router import router as org_router, tenant_router

__all__ = [
    # Models
    "Tenant",
    "Organization",

    # Services
    "TenantService",
    "OrganizationService",

    # Middleware
    "get_current_tenant",
    "get_current_organization",

    # Routers
    "org_router",
    "tenant_router",

    # Schemas
    "TenantCreate",
    "TenantUpdate",
    "TenantResponse",
    "OrganizationCreate",
    "OrganizationUpdate",
    "OrganizationResponse",
    "SetDefaultOrganizationRequest",
    "SetDefaultOrganizationResponse",
]
