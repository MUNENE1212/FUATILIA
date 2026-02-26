"""
Organization and Tenant Router
API endpoints for managing organizations and tenants
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.shared.database import get_db
from app.shared.schemas import ApiResponse, PaginatedResponse, PaginationParams
from app.modules.tenant.schemas import (
    OrganizationCreate, OrganizationUpdate, OrganizationResponse,
    TenantCreate, TenantUpdate, TenantResponse,
    SetDefaultOrganizationResponse
)
from app.modules.tenant.service import OrganizationService, TenantService
from app.modules.tenant.middleware import get_current_organization, get_current_tenant
from app.modules.auth.dependencies import get_current_user, get_current_superuser
from app.modules.auth.models import User

router = APIRouter(prefix="/organizations", tags=["Organizations"])

# ============================================================================
# Organization Endpoints
# ============================================================================


@router.post("", response_model=ApiResponse[OrganizationResponse], status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new organization

    Creates a new organization under the specified tenant.
    The creating user is automatically added as the first member.
    """
    try:
        org_service = OrganizationService(db)

        organization = await org_service.create_organization(
            org_data,
            current_user.id
        )

        return ApiResponse(
            success=True,
            message="Organization created successfully",
            data=OrganizationResponse.model_validate(organization)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred: {str(e)}"
        )


@router.get("", response_model=ApiResponse[List[OrganizationResponse]])
async def list_organizations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all organizations the user has access to

    Returns all organizations where the user is a member.
    """
    # Get user's organizations
    organizations = current_user.organizations

    return ApiResponse(
        success=True,
        message=f"Found {len(organizations)} organizations",
        data=[
            OrganizationResponse.model_validate(org)
            for org in organizations[skip:skip + limit]
        ]
    )


@router.get("/current", response_model=ApiResponse[OrganizationResponse])
async def get_current_organization(
    current_org = Depends(get_current_organization),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's default organization

    Returns the user's default organization details.
    """
    return ApiResponse(
        success=True,
        message="Organization retrieved successfully",
        data=OrganizationResponse.model_validate(current_org)
    )


@router.get("/{organization_id}", response_model=ApiResponse[OrganizationResponse])
async def get_organization(
    organization_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get organization by ID

    Returns organization details if user has access.
    """
    org_service = OrganizationService(db)

    organization = await org_service.get_organization_by_id(
        organization_id,
        load_relations=True
    )

    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    # Check if user has access
    if organization not in current_user.organizations:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this organization"
        )

    return ApiResponse(
        success=True,
        message="Organization retrieved successfully",
        data=OrganizationResponse.model_validate(organization)
    )


@router.patch("/{organization_id}", response_model=ApiResponse[OrganizationResponse])
async def update_organization(
    organization_id: int,
    org_data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update organization

    Updates organization details.
    User must be a member of the organization.
    """
    org_service = OrganizationService(db)

    # Check if user has access
    organization = await org_service.get_organization_by_id(organization_id)
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    if organization not in current_user.organizations:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this organization"
        )

    try:
        updated_org = await org_service.update_organization(
            organization_id,
            org_data
        )

        return ApiResponse(
            success=True,
            message="Organization updated successfully",
            data=OrganizationResponse.model_validate(updated_org)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{organization_id}", response_model=ApiResponse)
async def delete_organization(
    organization_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete organization

    Deletes an organization. Only superusers can delete organizations.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only superusers can delete organizations"
        )

    org_service = OrganizationService(db)

    success = await org_service.delete_organization(organization_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    return ApiResponse(
        success=True,
        message="Organization deleted successfully"
    )


@router.post("/default", response_model=ApiResponse[SetDefaultOrganizationResponse])
async def set_default_organization(
    organization_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Set default organization

    Sets the specified organization as the user's default.
    """
    org_service = OrganizationService(db)

    try:
        success = await org_service.set_default_organization(
            current_user.id,
            organization_id
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to set default organization"
            )

        # Get updated organization
        organization = await org_service.get_organization_by_id(organization_id)

        return ApiResponse(
            success=True,
            message="Default organization updated successfully",
            data=SetDefaultOrganizationResponse(
                success=True,
                message="Default organization set successfully",
                default_organization=OrganizationResponse.model_validate(organization)
            )
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{organization_id}/users", response_model=ApiResponse)
async def get_organization_users(
    organization_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all users in an organization

    Returns list of users who are members of this organization.
    """
    org_service = OrganizationService(db)

    # Check if user has access
    organization = await org_service.get_organization_by_id(organization_id)
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    if organization not in current_user.organizations:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this organization"
        )

    users = await org_service.get_organization_users(organization_id)

    return ApiResponse(
        success=True,
        message=f"Found {len(users)} users",
        data=[
            {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active
            }
            for user in users
        ]
    )


# ============================================================================
# Tenant Endpoints (Superuser Only)
# ============================================================================

tenant_router = APIRouter(prefix="/tenants", tags=["Tenants"])


@tenant_router.post("", response_model=ApiResponse[TenantResponse], status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: TenantCreate,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Create a new tenant (superuser only)"""
    try:
        tenant_service = TenantService(db)

        tenant = await tenant_service.create_tenant(tenant_data)

        return ApiResponse(
            success=True,
            message="Tenant created successfully",
            data=TenantResponse.model_validate(tenant)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@tenant_router.get("", response_model=ApiResponse[List[TenantResponse]])
async def list_tenants(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """List all tenants (superuser only)"""
    from sqlalchemy import select

    result = await db.execute(
        select(Tenant)
        .offset(skip)
        .limit(limit)
    )
    tenants = result.scalars().all()

    return ApiResponse(
        success=True,
        message=f"Found {len(tenants)} tenants",
        data=[TenantResponse.model_validate(t) for t in tenants]
    )


@tenant_router.get("/{tenant_id}", response_model=ApiResponse[TenantResponse])
async def get_tenant(
    tenant_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Get tenant by ID (superuser only)"""
    tenant_service = TenantService(db)

    tenant = await tenant_service.get_tenant_by_id(tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )

    return ApiResponse(
        success=True,
        message="Tenant retrieved successfully",
        data=TenantResponse.model_validate(tenant)
    )


@tenant_router.patch("/{tenant_id}", response_model=ApiResponse[TenantResponse])
async def update_tenant(
    tenant_id: int,
    tenant_data: TenantUpdate,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Update tenant (superuser only)"""
    tenant_service = TenantService(db)

    try:
        tenant = await tenant_service.update_tenant(tenant_id, tenant_data)

        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found"
            )

        return ApiResponse(
            success=True,
            message="Tenant updated successfully",
            data=TenantResponse.model_validate(tenant)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@tenant_router.delete("/{tenant_id}", response_model=ApiResponse)
async def delete_tenant(
    tenant_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Delete tenant (superuser only)"""
    tenant_service = TenantService(db)

    success = await tenant_service.delete_tenant(tenant_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )

    return ApiResponse(
        success=True,
        message="Tenant deleted successfully"
    )


@tenant_router.get("/{tenant_id}/organizations", response_model=ApiResponse[List[OrganizationResponse]])
async def get_tenant_organizations(
    tenant_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Get all organizations for a tenant (superuser only)"""
    org_service = OrganizationService(db)

    organizations = await org_service.get_organizations_by_tenant(tenant_id)

    return ApiResponse(
        success=True,
        message=f"Found {len(organizations)} organizations",
        data=[OrganizationResponse.model_validate(org) for org in organizations]
    )
