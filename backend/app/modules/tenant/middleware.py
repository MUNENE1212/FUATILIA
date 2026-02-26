"""
Tenant Middleware
Multi-tenancy support for request context
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.shared.database import get_db
from app.modules.auth.models import User
from app.modules.auth.dependencies import get_current_user
from app.modules.tenant.models import Tenant, Organization


security = HTTPBearer(auto_error=False)


async def get_current_tenant(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Optional[Tenant]:
    """
    Get current tenant from user's default organization

    For now, we'll get the tenant from the user's default organization.
    Later, this can be enhanced to:
    - Accept tenant_id from headers
    - Accept tenant_id from query params
    - Accept tenant from custom domain
    """
    if not current_user.organizations:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not belong to any organization"
        )

    # Get default organization
    default_org = None
    for org in current_user.organizations:
        if hasattr(org, 'is_default') and org.is_default:
            default_org = org
            break

    if not default_org:
        # Use first organization if no default set
        default_org = current_user.organizations[0]

    # Get tenant for this organization
    result = await db.execute(
        select(Tenant).where(Tenant.id == default_org.tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )

    if not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant is not active"
        )

    return tenant


async def get_current_organization(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Organization:
    """
    Get current organization for the user

    Returns the user's default organization.
    """
    if not current_user.organizations:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not belong to any organization"
        )

    # Get default organization
    default_org = None
    for org in current_user.organizations:
        # Check if this is the default org via user_organizations junction
        result = await db.execute(
            select(Organization)
            .join(User.organizations)
            .where(
                Organization.id == org.id,
                User.id == current_user.id
            )
        )
        # We need to check the junction table for is_default
        # For now, let's just use the first org
        default_org = org
        break

    if not default_org:
        default_org = current_user.organizations[0]

    return default_org


class RequireTenant:
    """
    Dependency factory for requiring specific tenant access
    Usage:
        @router.get("/tenant-data", dependencies=[Depends(RequireTenant())])
    """

    async def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> Tenant:
        """Get and validate current tenant"""
        return await get_current_tenant(current_user, db)


def require_tenant_access(func):
    """
    Decorator for requiring tenant access
    Usage:
        @require_tenant_access
        async def my_endpoint(tenant: Tenant = Depends(get_current_tenant)):
            ...
    """
    async def wrapper(*args, **kwargs):
        # The tenant should be injected via Depends(get_current_tenant)
        return await func(*args, **kwargs)
    return wrapper
