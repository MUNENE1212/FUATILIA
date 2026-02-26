"""
Create Admin User Script

Usage:
    python -m scripts.create_admin
    # Or with custom password:
    ADMIN_PASSWORD=YourSecurePassword123! python -m scripts.create_admin
"""
import asyncio
import os
import secrets
import sys
from sqlalchemy import select
from app.shared.database import AsyncSessionLocal
from app.modules.auth.models import User, Role
from app.shared.security import hash_password


def generate_secure_password() -> str:
    """Generate a secure random password"""
    return secrets.token_urlsafe(16) + "!Aa1"  # Ensures complexity requirements


async def create_admin_user():
    """Create first admin user"""
    # Get password from environment or generate one
    admin_password = os.getenv("ADMIN_PASSWORD")

    if not admin_password:
        admin_password = generate_secure_password()
        print("\n⚠️  No ADMIN_PASSWORD environment variable set.")
        print("   Generated a secure random password (shown below).\n")

    async with AsyncSessionLocal() as db:
        # Check if admin already exists
        result = await db.execute(select(User).where(User.email == "admin@smartbiz.com"))
        existing_user = result.scalar_one_or_none()

        if existing_user:
            print(f"✓ Admin user already exists: {existing_user.email}")
            print(f"  User ID: {existing_user.id}")
            print(f"  Tenant ID: {existing_user.tenant_id}")
            return

        # Get admin role
        result = await db.execute(select(Role).where(Role.name == "superadmin"))
        admin_role = result.scalar_one_or_none()

        if not admin_role:
            print("❌ Admin role not found! Please run seed_auth.py first.")
            sys.exit(1)

        # Create admin user with secure password
        admin_user = User(
            email="admin@smartbiz.com",
            first_name="SmartBiz",
            last_name="Admin",
            phone="+254700000000",
            password_hash=hash_password(admin_password),
            is_active=True,
            is_superuser=True
        )

        # Assign admin role
        admin_user.roles.append(admin_role)

        db.add(admin_user)
        await db.commit()
        await db.refresh(admin_user)

        print()
        print("=" * 50)
        print("✅ ADMIN USER CREATED SUCCESSFULLY!")
        print("=" * 50)
        print()
        print("Login Credentials:")
        print(f"  Email:    {admin_user.email}")
        print(f"  Password: {admin_password}")
        print()
        print("⚠️  SAVE THIS PASSWORD SECURELY - It will not be shown again!")
        print()
        print("User Details:")
        print(f"  User ID:          {admin_user.id}")
        print(f"  Full Name:        {admin_user.full_name}")
        print(f"  Role:             superadmin")
        print(f"  Is Superuser:     {admin_user.is_superuser}")
        print()
        print("⚠️  IMPORTANT:")
        print("  - User is associated with Tenant ID: 1 (Default Tenant)")
        print("  - Default Organization ID: 1")
        print("  - Change password after first login!")
        print()
        print("Next Steps:")
        print("  1. Start backend: uvicorn app.main:app --reload")
        print("  2. Login at: http://localhost:8000/api/v1/auth/login")
        print("  3. Change password immediately!")
        print()
        print("=" * 50)


if __name__ == "__main__":
    asyncio.run(create_admin_user())
