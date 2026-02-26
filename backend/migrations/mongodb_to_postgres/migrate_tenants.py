"""
Tenant Migration Script

Migrates tenant data from MongoDB to PostgreSQL.
Since v1 is single-tenant, creates a default tenant for all v1 data.
"""

import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class TenantMigrator(BaseMigrator):
    """
    Migrate tenant data from MongoDB to PostgreSQL.

    Since Smartbiz v1 is single-tenant, this creates a default tenant
    to hold all migrated data. The tenant configuration can be customized
    via environment variables.
    """

    entity_name = "tenants"
    source_collection = "users"  # v1 doesn't have a tenants collection
    target_table = "tenants"

    def __init__(
        self,
        config: MigrationConfig,
        mongo_conn: MongoDBConnection,
        postgres_conn: PostgreSQLConnection,
        id_mapper: IDMapper,
    ):
        super().__init__(config, mongo_conn, postgres_conn, id_mapper)
        self._tenant_created = False
        self._tenant_id: Optional[int] = None

    async def count_source(self) -> int:
        """
        Always returns 1 since we create a single default tenant.

        Returns:
            1 (single tenant to create)
        """
        return 1

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Create the default tenant record.

        Args:
            mongo_record: Not used for tenant migration

        Returns:
            Default tenant data
        """
        return {
            "name": self.config.default_tenant_name,
            "slug": self.config.default_tenant_slug,
            "domain": None,
            "settings": '{"theme": "default", "features": {"inventory": true, "sales": true}}',
            "plan": "pro",
            "subscription_status": "active",
            "trial_ends_at": None,
            "subscription_ends_at": None,
            "max_users": 50,
            "max_storage_gb": 100,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert tenant and get the generated ID.

        Args:
            session: SQLAlchemy session
            record: Tenant record to insert
        """
        # Check if tenant already exists
        existing = await session.execute(
            "SELECT id FROM tenants WHERE slug = :slug",
            {"slug": record["slug"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            self._tenant_id = existing_row[0]
            self.logger.info(f"Tenant already exists with ID: {self._tenant_id}")
        else:
            result = await session.execute(
                """
                INSERT INTO tenants (
                    name, slug, domain, settings, plan, subscription_status,
                    trial_ends_at, subscription_ends_at, max_users, max_storage_gb,
                    is_active, created_at, updated_at
                ) VALUES (
                    :name, :slug, :domain, :settings, :plan, :subscription_status,
                    :trial_ends_at, :subscription_ends_at, :max_users, :max_storage_gb,
                    :is_active, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            self._tenant_id = result.scalar()
            self.logger.info(f"Created tenant with ID: {self._tenant_id}")

        # Store mapping for reference
        self.id_mapper.set_mapping("tenants", "default", self._tenant_id)
        self._tenant_created = True

    @property
    def tenant_id(self) -> int:
        """
        Get the created/default tenant ID.

        Returns:
            Tenant ID

        Raises:
            ValueError: If tenant has not been created yet
        """
        if self._tenant_id is None:
            raise ValueError("Tenant has not been created. Run migrate() first.")
        return self._tenant_id

    async def migrate(self) -> MigrationResult:
        """
        Execute tenant migration.

        Creates a single default tenant for all v1 data.

        Returns:
            MigrationResult with statistics
        """
        self.logger.info("Creating default tenant for migrated v1 data...")

        result = MigrationResult(entity_name=self.entity_name)
        result.source_count = 1

        try:
            async with self.postgres_conn.get_async_session() as session:
                transformed = self.transform_record({})

                if not self.config.dry_run:
                    await self._insert_record(session, transformed)
                    result.migrated_count = 1
                else:
                    self.logger.info(f"[DRY RUN] Would create tenant: {transformed}")
                    result.migrated_count = 1

        except Exception as e:
            self.logger.error(f"Tenant migration failed: {e}")
            result.add_error(str(e))
            raise

        self.logger.info(f"Tenant migration complete: {result}")
        return result

    async def get_or_create_tenant_id(self) -> int:
        """
        Get existing tenant ID or create if not exists.

        This is useful for dependent migrations that need the tenant ID.

        Returns:
            Tenant ID
        """
        if self._tenant_id is not None:
            return self._tenant_id

        # Check if tenant exists
        async with self.postgres_conn.get_async_session() as session:
            result = await session.execute(
                "SELECT id FROM tenants WHERE slug = :slug",
                {"slug": self.config.default_tenant_slug},
            )
            row = result.fetchone()

            if row:
                self._tenant_id = row[0]
                self.id_mapper.set_mapping("tenants", "default", self._tenant_id)
                return self._tenant_id

        # Create tenant
        migration_result = await self.migrate()
        if migration_result.error_count > 0:
            raise RuntimeError("Failed to create tenant")

        return self._tenant_id


async def migrate_tenants(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
) -> MigrationResult:
    """
    Convenience function to migrate tenants.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance

    Returns:
        MigrationResult
    """
    migrator = TenantMigrator(config, mongo_conn, postgres_conn, id_mapper)
    return await migrator.migrate()
