"""
Seed Authentication Data
Script to populate initial roles and permissions
"""

import asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import AsyncSessionLocal, Base, engine
from app.modules.auth.models import Role, Permission
from app.modules.tenant.models import Tenant, Organization
from app.shared.security import hash_password


# Define all permissions
PERMISSIONS = [
    # User management
    {"name": "users.create", "description": "Create new users", "resource": "users", "action": "create"},
    {"name": "users.read", "description": "View users", "resource": "users", "action": "read"},
    {"name": "users.update", "description": "Update users", "resource": "users", "action": "update"},
    {"name": "users.delete", "description": "Delete users", "resource": "users", "action": "delete"},

    # Role management
    {"name": "roles.create", "description": "Create new roles", "resource": "roles", "action": "create"},
    {"name": "roles.read", "description": "View roles", "resource": "roles", "action": "read"},
    {"name": "roles.update", "description": "Update roles", "resource": "roles", "action": "update"},
    {"name": "roles.delete", "description": "Delete roles", "resource": "roles", "action": "delete"},

    # Tenant management
    {"name": "tenants.create", "description": "Create new tenants", "resource": "tenants", "action": "create"},
    {"name": "tenants.read", "description": "View tenants", "resource": "tenants", "action": "read"},
    {"name": "tenants.update", "description": "Update tenants", "resource": "tenants", "action": "update"},
    {"name": "tenants.delete", "description": "Delete tenants", "resource": "tenants", "action": "delete"},

    # Organization management
    {"name": "organizations.create", "description": "Create new organizations", "resource": "organizations", "action": "create"},
    {"name": "organizations.read", "description": "View organizations", "resource": "organizations", "action": "read"},
    {"name": "organizations.update", "description": "Update organizations", "resource": "organizations", "action": "update"},
    {"name": "organizations.delete", "description": "Delete organizations", "resource": "organizations", "action": "delete"},

    # Product management
    {"name": "products.create", "description": "Create new products", "resource": "products", "action": "create"},
    {"name": "products.read", "description": "View products", "resource": "products", "action": "read"},
    {"name": "products.update", "description": "Update products", "resource": "products", "action": "update"},
    {"name": "products.delete", "description": "Delete products", "resource": "products", "action": "delete"},

    # Sales management
    {"name": "sales.create", "description": "Create new sales", "resource": "sales", "action": "create"},
    {"name": "sales.read", "description": "View sales", "resource": "sales", "action": "read"},
    {"name": "sales.update", "description": "Update sales", "resource": "sales", "action": "update"},
    {"name": "sales.delete", "description": "Delete sales", "resource": "sales", "action": "delete"},

    # Inventory management
    {"name": "inventory.create", "description": "Create inventory records", "resource": "inventory", "action": "create"},
    {"name": "inventory.read", "description": "View inventory", "resource": "inventory", "action": "read"},
    {"name": "inventory.update", "description": "Update inventory", "resource": "inventory", "action": "update"},
    {"name": "inventory.delete", "description": "Delete inventory records", "resource": "inventory", "action": "delete"},

    # Reports
    {"name": "reports.read", "description": "View reports", "resource": "reports", "action": "read"},
    {"name": "reports.create", "description": "Create reports", "resource": "reports", "action": "create"},
    {"name": "reports.export", "description": "Export reports", "resource": "reports", "action": "export"},

    # Settings
    {"name": "settings.read", "description": "View settings", "resource": "settings", "action": "read"},
    {"name": "settings.update", "description": "Update settings", "resource": "settings", "action": "update"},
]


# Define roles with their permissions
ROLES = [
    {
        "name": "superadmin",
        "description": "Full system access",
        "is_system_role": True,
        "permissions": "*"  # All permissions
    },
    {
        "name": "admin",
        "description": "Organization administrator",
        "is_system_role": True,
        "permissions": [
            "users.read", "users.update",
            "roles.read",
            "organizations.read", "organizations.update",
            "products.*",
            "sales.*",
            "inventory.*",
            "reports.*",
            "settings.read"
        ]
    },
    {
        "name": "manager",
        "description": "Store manager",
        "is_system_role": True,
        "permissions": [
            "products.read",
            "sales.read", "sales.create",
            "inventory.read", "inventory.update",
            "reports.read"
        ]
    },
    {
        "name": "cashier",
        "description": "Sales cashier",
        "is_system_role": True,
        "permissions": [
            "products.read",
            "sales.create", "sales.read",
            "inventory.read"
        ]
    },
    {
        "name": "viewer",
        "description": "Read-only access",
        "is_system_role": True,
        "permissions": [
            "products.read",
            "sales.read",
            "inventory.read",
            "reports.read"
        ]
    }
]


async def seed_permissions():
    """Create all permissions"""
    async with AsyncSessionLocal() as db:
        # Check if permissions already exist
        from sqlalchemy import select, func
        result = await db.execute(select(func.count(Permission.id)))
        count = result.scalar()

        if count > 0:
            print(f"✓ Permissions already exist ({count} permissions)")
            return

        # Create permissions
        permissions = []
        for perm_data in PERMISSIONS:
            permission = Permission(**perm_data)
            permissions.append(permission)

        db.add_all(permissions)
        await db.commit()

        print(f"✓ Created {len(permissions)} permissions")


async def seed_roles():
    """Create all roles with permissions"""
    async with AsyncSessionLocal() as db:
        # Check if roles already exist
        from sqlalchemy import select, func
        result = await db.execute(select(func.count(Role.id)))
        count = result.scalar()

        if count > 0:
            print(f"✓ Roles already exist ({count} roles)")
            return

        # Get all permissions
        result = await db.execute(select(Permission))
        all_permissions = result.scalars().all()

        # Create roles
        for role_data in ROLES:
            role = Role(
                name=role_data["name"],
                description=role_data["description"],
                is_system_role=role_data["is_system_role"]
            )

            # Assign permissions
            permission_names = role_data["permissions"]
            if permission_names == "*":
                # Superadmin gets all permissions
                role.permissions = all_permissions
            else:
                # Parse permission names (support wildcard, e.g., "products.*")
                for perm_name in permission_names:
                    if ".*" in perm_name:
                        # Wildcard: get all permissions for this resource
                        resource = perm_name.replace(".*", "")
                        resource_perms = [p for p in all_permissions if p.resource == resource]
                        role.permissions.extend(resource_perms)
                    else:
                        # Specific permission
                        perm = next((p for p in all_permissions if p.name == perm_name), None)
                        if perm:
                            role.permissions.append(perm)

            db.add(role)

        await db.commit()
        print(f"✓ Created {len(ROLES)} roles")


async def seed_default_tenant():
    """Create default tenant for development"""
    async with AsyncSessionLocal() as db:
        # Check if tenant exists
        from sqlalchemy import select, func
        result = await db.execute(select(func.count(Tenant.id)))
        count = result.scalar()

        if count > 0:
            print(f"✓ Tenants already exist ({count} tenants)")
            return

        # Create default tenant
        tenant = Tenant(
            name="Default Tenant",
            slug="default",
            plan="pro",
            subscription_status="active",
            max_users=100,
            max_storage_gb=100
        )

        db.add(tenant)
        await db.flush()  # Get the tenant ID

        # Create default organization
        organization = Organization(
            tenant_id=tenant.id,
            name="Default Organization",
            code="DEFAULT",
            currency="USD",
            timezone="UTC"
        )

        db.add(organization)
        await db.commit()

        print(f"✓ Created default tenant and organization (ID: {tenant.id})")


async def main():
    """Main seed function"""
    print("Starting database seeding...")
    print()

    await seed_permissions()
    await seed_roles()
    await seed_default_tenant()

    print()
    print("✓ Database seeding completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())
