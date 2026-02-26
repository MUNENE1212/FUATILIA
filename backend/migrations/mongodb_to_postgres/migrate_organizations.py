"""
Organization Migration Script

Migrates organization data from MongoDB to PostgreSQL.
Since v1 is single-tenant with no organization concept, creates a default organization.
"""

import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult
from .migrate_tenants import TenantMigrator


class OrganizationMigrator(BaseMigrator):
    """
    Migrate organization data from MongoDB to PostgreSQL.

    Since Smartbiz v1 doesn't have organizations (it's single-tenant),
    this creates a default organization to hold all migrated data.
    """

    entity_name = "organizations"
    source_collection = "users"  # v1 doesn't have organizations
    target_table = "organizations"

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
        self._organization_id: Optional[int] = None

    async def count_source(self) -> int:
        """
        Always returns 1 since we create a single default organization.

        Returns:
            1 (single organization to create)
        """
        return 1

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Create the default organization record.

        Args:
            mongo_record: Not used for organization migration

        Returns:
            Default organization data
        """
        return {
            "tenant_id": self._tenant_id,
            "name": self.config.default_org_name,
            "code": self.config.default_org_code,
            "address": None,
            "phone": None,
            "email": None,
            "tax_id": None,
            "business_type": "Retail",
            "currency": "KES",
            "timezone": "Africa/Nairobi",
            "date_format": "DD/MM/YYYY",
            "fiscal_year_start": 1,
            "fiscal_year_end": 12,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert organization and get the generated ID.

        Args:
            session: SQLAlchemy session
            record: Organization record to insert
        """
        # Check if organization already exists
        existing = await session.execute(
            "SELECT id FROM organizations WHERE tenant_id = :tenant_id AND code = :code",
            {"tenant_id": record["tenant_id"], "code": record["code"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            self._organization_id = existing_row[0]
            self.logger.info(f"Organization already exists with ID: {self._organization_id}")
        else:
            result = await session.execute(
                """
                INSERT INTO organizations (
                    tenant_id, name, code, address, phone, email, tax_id,
                    business_type, currency, timezone, date_format,
                    fiscal_year_start, fiscal_year_end, is_active, created_at, updated_at
                ) VALUES (
                    :tenant_id, :name, :code, :address, :phone, :email, :tax_id,
                    :business_type, :currency, :timezone, :date_format,
                    :fiscal_year_start, :fiscal_year_end, :is_active, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            self._organization_id = result.scalar()
            self.logger.info(f"Created organization with ID: {self._organization_id}")

        # Store mapping for reference
        self.id_mapper.set_mapping("organizations", "default", self._organization_id)

    @property
    def organization_id(self) -> int:
        """
        Get the created/default organization ID.

        Returns:
            Organization ID

        Raises:
            ValueError: If organization has not been created yet
        """
        if self._organization_id is None:
            raise ValueError("Organization has not been created. Run migrate() first.")
        return self._organization_id

    async def migrate(self) -> MigrationResult:
        """
        Execute organization migration.

        Creates a single default organization for all v1 data.

        Returns:
            MigrationResult with statistics
        """
        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before organizations")
            self._tenant_id = tenant_mapping

        self.logger.info(f"Creating default organization under tenant {self._tenant_id}...")

        result = MigrationResult(entity_name=self.entity_name)
        result.source_count = 1

        try:
            async with self.postgres_conn.get_async_session() as session:
                transformed = self.transform_record({})

                if not self.config.dry_run:
                    await self._insert_record(session, transformed)
                    result.migrated_count = 1
                else:
                    self.logger.info(f"[DRY RUN] Would create organization: {transformed}")
                    result.migrated_count = 1

        except Exception as e:
            self.logger.error(f"Organization migration failed: {e}")
            result.add_error(str(e))
            raise

        self.logger.info(f"Organization migration complete: {result}")
        return result


async def migrate_organizations(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate organizations.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID (will be fetched from mapper if not provided)

    Returns:
        MigrationResult
    """
    migrator = OrganizationMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
