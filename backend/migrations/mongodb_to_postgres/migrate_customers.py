"""
Customer Migration Script

Migrates customer/debtor data from MongoDB to PostgreSQL.
Transforms v1 debtor schema to v2 customer schema.
"""

import logging
from datetime import datetime
from typing import Optional
import uuid

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class CustomerMigrator(BaseMigrator):
    """
    Migrate customer/debtor data from MongoDB to PostgreSQL.

    Transforms the v1 debtor schema to v2 customer schema with
    credit limit and balance tracking.
    """

    entity_name = "customers"
    source_collection = "debtors"
    target_table = "customers"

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

    async def pre_migrate(self) -> None:
        """Prepare for customer migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before customers")
            self._tenant_id = tenant_mapping

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 debtor to v2 customer format.

        Args:
            mongo_record: MongoDB debtor document

        Returns:
            Transformed customer record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))
        custom_id = mongo_record.get("custom_id", f"CUST-{uuid.uuid4().hex[:8].upper()}")

        # Get creator ID from mapping
        created_by_id = None
        created_by = mongo_record.get("created_by")
        if created_by:
            created_by_id = self.id_mapper.get_mapping("users", self.object_id_to_str(created_by))

        # Calculate available credit
        credit_limit = self.safe_float(mongo_record.get("credit_limit", 0))
        current_debt = self.safe_float(mongo_record.get("current_debt", 0))
        available_credit = max(0, credit_limit - current_debt)

        # Determine customer type
        is_whitelisted = mongo_record.get("is_whitelisted", False)
        customer_type = "account" if is_whitelisted else "walk-in"

        return {
            "tenant_id": self._tenant_id,
            "name": self.truncate_string(mongo_record.get("name", "Unknown Customer"), 255),
            "code": custom_id,
            "custom_id": custom_id,
            "phone_number": mongo_record.get("phone_number"),
            "email": mongo_record.get("email"),
            "address": mongo_record.get("address"),
            "city": None,
            "customer_type": customer_type,
            "is_whitelisted": is_whitelisted,
            "credit_limit": credit_limit,
            "current_balance": current_debt,
            "available_credit": available_credit,
            "is_active": mongo_record.get("is_active", True),
            "is_blocked": False,
            "notes": mongo_record.get("notes"),
            "extended_extended_metadata": None,
            "created_by": created_by_id,
            "updated_by": None,
            "created_at": self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow(),
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or datetime.utcnow(),
            "is_active_flag": True,
            "_mongo_id": mongo_id,
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a customer record.

        Args:
            record: Transformed customer record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("name"):
            errors.append("Customer name is required")
        if not record.get("code"):
            errors.append("Customer code is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert customer into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed customer record
        """
        mongo_id = record.pop("_mongo_id")
        record.pop("is_active_flag", None)

        # Check if customer already exists by code
        existing = await session.execute(
            "SELECT id FROM customers WHERE tenant_id = :tenant_id AND code = :code",
            {"tenant_id": record["tenant_id"], "code": record["code"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            customer_id = existing_row[0]
            self.logger.debug(f"Customer already exists: {record['code']} (ID: {customer_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO customers (
                    tenant_id, name, code, custom_id, phone_number, email, address,
                    city, customer_type, is_whitelisted, credit_limit, current_balance,
                    available_credit, is_active, is_blocked, notes, extended_extended_metadata,
                    created_by, updated_by, created_at, updated_at
                ) VALUES (
                    :tenant_id, :name, :code, :custom_id, :phone_number, :email, :address,
                    :city, :customer_type, :is_whitelisted, :credit_limit, :current_balance,
                    :available_credit, :is_active, :is_blocked, :notes, :extended_extended_metadata,
                    :created_by, :updated_by, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            customer_id = result.scalar()
            self.logger.debug(f"Created customer: {record['name']} (ID: {customer_id})")

        # Store ID mapping
        self.id_mapper.set_mapping("customers", mongo_id, customer_id)
        # Also store by custom_id for lookups
        if record.get("custom_id"):
            self.id_mapper.set_mapping("customers_by_code", record["custom_id"], customer_id)


async def migrate_customers(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate customers.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID

    Returns:
        MigrationResult
    """
    migrator = CustomerMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
