"""
User Migration Script

Migrates user data from MongoDB to PostgreSQL.
Transforms v1 user schema to v2 schema with proper role assignments.
"""

import logging
import secrets
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class UserMigrator(BaseMigrator):
    """
    Migrate user data from MongoDB to PostgreSQL.

    Transforms the v1 user schema (with id_number, full_name, role, phone_number)
    to v2 schema (with email, first_name, last_name, phone, roles).
    """

    entity_name = "users"
    source_collection = "users"
    target_table = "users"

    def __init__(
        self,
        config: MigrationConfig,
        mongo_conn: MongoDBConnection,
        postgres_conn: PostgreSQLConnection,
        id_mapper: IDMapper,
        tenant_id: Optional[int] = None,
    ):
        super().__init__(config, mongo_conn, postgres_conn, id_mapper)
        self._tenant_id = tenant_id
        self._role_map: dict[str, int] = {}

    async def pre_migrate(self) -> None:
        """Load existing roles and prepare for migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before users")
            self._tenant_id = tenant_mapping

        # Load role mappings
        await self._load_roles()

    async def _load_roles(self) -> None:
        """Load existing roles from PostgreSQL."""
        async with self.postgres_conn.get_async_session() as session:
            result = await session.execute("SELECT id, name FROM roles")
            for row in result:
                self._role_map[row[1]] = row[0]

        # Ensure required roles exist
        required_roles = ["manager", "operator", "admin"]
        for role_name in required_roles:
            if role_name not in self._role_map:
                self.logger.warning(f"Role '{role_name}' not found in database. Users with this role may need manual assignment.")

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 user to v2 format.

        Args:
            mongo_record: MongoDB user document

        Returns:
            Transformed user record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))

        # Parse name into first/last
        full_name = mongo_record.get("full_name", "")
        name_parts = full_name.split(maxsplit=1)
        first_name = name_parts[0] if name_parts else "Unknown"
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        # Generate email from id_number if not present
        id_number = mongo_record.get("id_number", "")
        email = f"{id_number.lower()}@migrated.smartbiz.local"

        # Map v1 role to v2 role
        v1_role = mongo_record.get("role", "operator")

        return {
            "tenant_id": self._tenant_id,
            "email": email,
            "phone": mongo_record.get("phone_number"),
            "password_hash": mongo_record.get("password", ""),
            "first_name": self.truncate_string(first_name, 100),
            "last_name": self.truncate_string(last_name, 100),
            "avatar_url": None,
            "is_verified": True,  # Existing users are already verified
            "is_superuser": v1_role == "manager",
            "last_login_at": self.parse_datetime(mongo_record.get("last_login")),
            "login_count": 0,
            "failed_login_attempts": 0,
            "locked_until": None,
            "password_reset_token": None,
            "password_reset_expires_at": None,
            "verification_token": None,
            "verified_at": self.parse_datetime(mongo_record.get("created_at")),
            "two_factor_enabled": False,
            "two_factor_secret": None,
            "timezone": "Africa/Nairobi",
            "language": "en",
            "currency": "KES",
            "is_active": mongo_record.get("is_active", True),
            "created_at": self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow(),
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or datetime.utcnow(),
            # Store v1 data for reference
            "_mongo_id": mongo_id,
            "_v1_role": v1_role,
            "_v1_id_number": id_number,
            "_first_login": mongo_record.get("first_login", False),
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a user record.

        Args:
            record: Transformed user record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("email"):
            errors.append("Email is required")
        if not record.get("first_name"):
            errors.append("First name is required")
        if not record.get("password_hash"):
            errors.append("Password hash is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert user and assign role.

        Args:
            session: SQLAlchemy session
            record: Transformed user record
        """
        # Extract metadata
        mongo_id = record.pop("_mongo_id")
        v1_role = record.pop("_v1_role")
        v1_id_number = record.pop("_v1_id_number")
        first_login = record.pop("_first_login")

        # Check if user already exists by email
        existing = await session.execute(
            "SELECT id FROM users WHERE email = :email",
            {"email": record["email"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            user_id = existing_row[0]
            self.logger.debug(f"User already exists with ID: {user_id}")
        else:
            # Insert user
            result = await session.execute(
                """
                INSERT INTO users (
                    tenant_id, email, phone, password_hash, first_name, last_name,
                    avatar_url, is_verified, is_superuser, last_login_at, login_count,
                    failed_login_attempts, locked_until, password_reset_token,
                    password_reset_expires_at, verification_token, verified_at,
                    two_factor_enabled, two_factor_secret, timezone, language, currency,
                    is_active, created_at, updated_at
                ) VALUES (
                    :tenant_id, :email, :phone, :password_hash, :first_name, :last_name,
                    :avatar_url, :is_verified, :is_superuser, :last_login_at, :login_count,
                    :failed_login_attempts, :locked_until, :password_reset_token,
                    :password_reset_expires_at, :verification_token, :verified_at,
                    :two_factor_enabled, :two_factor_secret, :timezone, :language, :currency,
                    :is_active, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            user_id = result.scalar()

            # Assign role
            role_id = self._role_map.get(v1_role) or self._role_map.get("operator")
            if role_id:
                await session.execute(
                    "INSERT INTO user_roles (user_id, role_id, created_at) VALUES (:user_id, :role_id, NOW())",
                    {"user_id": user_id, "role_id": role_id},
                )

            self.logger.debug(f"Created user '{record['email']}' with ID: {user_id}")

        # Store ID mapping
        self.id_mapper.set_mapping("users", mongo_id, user_id)

        # Also store by id_number for lookups
        if v1_id_number:
            self.id_mapper.set_mapping("users_by_id_number", v1_id_number, user_id)


async def migrate_users(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate users.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID

    Returns:
        MigrationResult
    """
    migrator = UserMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
