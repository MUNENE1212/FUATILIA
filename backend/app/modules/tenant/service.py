"""
Tenant Service
Business logic for tenant and organization management
"""

from typing import Optional, List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.tenant.models import Tenant, Organization
from app.modules.tenant.schemas import (
    TenantCreate, TenantUpdate,
    OrganizationCreate, OrganizationUpdate,
    SetDefaultOrganizationRequest
)
from app.modules.auth.models import User


class TenantService:
    """Service for tenant management"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_tenant(self, tenant_data: TenantCreate) -> Tenant:
        """Create a new tenant"""
        # Check if slug already exists
        existing = await self.get_tenant_by_slug(tenant_data.slug)
        if existing:
            raise ValueError(f"Tenant with slug '{tenant_data.slug}' already exists")

        # Check if domain already exists
        if tenant_data.domain:
            existing_domain = await self.get_tenant_by_domain(tenant_data.domain)
            if existing_domain:
                raise ValueError(f"Tenant with domain '{tenant_data.domain}' already exists")

        tenant = Tenant(**tenant_data.model_dump())
        self.db.add(tenant)
        await self.db.commit()
        await self.db.refresh(tenant)

        return tenant

    async def get_tenant_by_id(self, tenant_id: int) -> Optional[Tenant]:
        """Get tenant by ID"""
        result = await self.db.execute(
            select(Tenant).where(Tenant.id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug"""
        result = await self.db.execute(
            select(Tenant).where(Tenant.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_tenant_by_domain(self, domain: str) -> Optional[Tenant]:
        """Get tenant by custom domain"""
        result = await self.db.execute(
            select(Tenant).where(Tenant.domain == domain)
        )
        return result.scalar_one_or_none()

    async def update_tenant(self, tenant_id: int, tenant_data: TenantUpdate) -> Optional[Tenant]:
        """Update tenant"""
        tenant = await self.get_tenant_by_id(tenant_id)
        if not tenant:
            return None

        # Check if new slug conflicts
        if tenant_data.slug and tenant_data.slug != tenant.slug:
            existing = await self.get_tenant_by_slug(tenant_data.slug)
            if existing:
                raise ValueError(f"Tenant with slug '{tenant_data.slug}' already exists")

        # Check if new domain conflicts
        if tenant_data.domain and tenant_data.domain != tenant.domain:
            existing = await self.get_tenant_by_domain(tenant_data.domain)
            if existing:
                raise ValueError(f"Tenant with domain '{tenant_data.domain}' already exists")

        # Update fields
        update_data = tenant_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(tenant, field, value)

        await self.db.commit()
        await self.db.refresh(tenant)

        return tenant

    async def delete_tenant(self, tenant_id: int) -> bool:
        """Delete tenant (cascade deletes organizations)"""
        tenant = await self.get_tenant_by_id(tenant_id)
        if not tenant:
            return False

        await self.db.delete(tenant)
        await self.db.commit()

        return True


class OrganizationService:
    """Service for organization management"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_organization(
        self,
        org_data: OrganizationCreate,
        owner_id: int
    ) -> Organization:
        """Create a new organization"""
        # Verify tenant exists
        tenant_service = TenantService(self.db)
        tenant = await tenant_service.get_tenant_by_id(org_data.tenant_id)
        if not tenant:
            raise ValueError(f"Tenant with ID {org_data.tenant_id} not found")

        # Check if organization code already exists in this tenant
        existing = await self.get_organization_by_code(
            org_data.tenant_id,
            org_data.code
        )
        if existing:
            raise ValueError(
                f"Organization with code '{org_data.code}' "
                f"already exists in this tenant"
            )

        # Create organization
        org = Organization(**org_data.model_dump())
        self.db.add(org)
        await self.db.flush()  # Get the organization ID

        # Add owner to the organization
        await self.add_user_to_organization(org.id, owner_id, is_default=True)

        await self.db.commit()
        await self.db.refresh(org)

        return org

    async def get_organization_by_id(
        self,
        organization_id: int,
        load_relations: bool = False
    ) -> Optional[Organization]:
        """Get organization by ID"""
        query = select(Organization).where(Organization.id == organization_id)

        if load_relations:
            query = query.options(
                selectinload(Organization.tenant),
                selectinload(Organization.users)
            )

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_organization_by_code(
        self,
        tenant_id: int,
        code: str
    ) -> Optional[Organization]:
        """Get organization by tenant ID and code"""
        result = await self.db.execute(
            select(Organization).where(
                and_(
                    Organization.tenant_id == tenant_id,
                    Organization.code == code
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_organizations_by_tenant(
        self,
        tenant_id: int
    ) -> List[Organization]:
        """Get all organizations for a tenant"""
        result = await self.db.execute(
            select(Organization)
            .where(Organization.tenant_id == tenant_id)
            .order_by(Organization.name)
        )
        return result.scalars().all()

    async def update_organization(
        self,
        organization_id: int,
        org_data: OrganizationUpdate
    ) -> Optional[Organization]:
        """Update organization"""
        org = await self.get_organization_by_id(organization_id)
        if not org:
            return None

        # Check if new code conflicts
        if org_data.code and org_data.code != org.code:
            existing = await self.get_organization_by_code(
                org.tenant_id,
                org_data.code
            )
            if existing:
                raise ValueError(
                    f"Organization with code '{org_data.code}' "
                    f"already exists in this tenant"
                )

        # Update fields
        update_data = org_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(org, field, value)

        await self.db.commit()
        await self.db.refresh(org)

        return org

    async def delete_organization(self, organization_id: int) -> bool:
        """Delete organization"""
        org = await self.get_organization_by_id(organization_id)
        if not org:
            return False

        await self.db.delete(org)
        await self.db.commit()

        return True

    async def add_user_to_organization(
        self,
        organization_id: int,
        user_id: int,
        is_default: bool = False
    ) -> bool:
        """
        Add user to organization

        Args:
            organization_id: Organization ID
            user_id: User ID
            is_default: Whether this is the user's default organization

        Returns:
            True if successful, False otherwise
        """
        # Check if organization exists
        org = await self.get_organization_by_id(organization_id)
        if not org:
            return False

        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False

        # Check if user already in organization
        if org in user.organizations:
            return False

        # If setting as default, unset previous default
        if is_default:
            for existing_org in user.organizations:
                # Need to update the junction table
                pass  # Will handle with raw SQL if needed

        # Add user to organization
        user.organizations.append(org)
        await self.db.commit()

        return True

    async def remove_user_from_organization(
        self,
        organization_id: int,
        user_id: int
    ) -> bool:
        """Remove user from organization"""
        # Check if organization exists
        org = await self.get_organization_by_id(organization_id)
        if not org:
            return False

        # Get user
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False

        # Check if user is in organization
        if org not in user.organizations:
            return False

        # Remove user from organization
        user.organizations.remove(org)
        await self.db.commit()

        return True

    async def set_default_organization(
        self,
        user_id: int,
        organization_id: int
    ) -> bool:
        """
        Set user's default organization

        Args:
            user_id: User ID
            organization_id: Organization ID to set as default

        Returns:
            True if successful
        """
        # Check if organization exists
        org = await self.get_organization_by_id(organization_id)
        if not org:
            raise ValueError("Organization not found")

        # Get user
        result = await self.db.execute(
            select(User).options(selectinload(User.organizations))
            .where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found")

        # Check if user belongs to this organization
        if org not in user.organizations:
            raise ValueError("User does not belong to this organization")

        # Update junction table to set is_default=True
        # First, set all orgs to is_default=False
        from sqlalchemy import update, Table, MetaData
        metadata = MetaData()
        user_orgs_table = Table(
            'user_organizations',
            metadata,
            autoload_with=self.db.bind
        )

        stmt = (
            update(user_orgs_table)
            .where(user_orgs_table.c.user_id == user_id)
            .values(is_default=False)
        )
        await self.db.execute(stmt)

        # Set new default
        stmt = (
            update(user_orgs_table)
            .where(
                and_(
                    user_orgs_table.c.user_id == user_id,
                    user_orgs_table.c.organization_id == organization_id
                )
            )
            .values(is_default=True)
        )
        await self.db.execute(stmt)

        await self.db.commit()

        return True

    async def get_organization_users(
        self,
        organization_id: int
    ) -> List[User]:
        """Get all users in an organization"""
        result = await self.db.execute(
            select(User)
            .join(User.organizations)
            .where(Organization.id == organization_id)
        )
        return result.scalars().all()
