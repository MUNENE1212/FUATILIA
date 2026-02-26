"""
Cash Account Migration Script

Migrates cash account data from MongoDB to PostgreSQL.
Sets up the financial account structure for v2.
"""

import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


# Map v1 account types to v2 enum values
V1_TO_V2_ACCOUNT_TYPES = {
    "cash_register": "cash_box",
    "cash_box": "cash_box",
    "bank_account": "bank_account",
    "mobile_money": "mobile_money",
    "petty_cash": "petty_cash",
    "savings": "savings",
    "other": "cash_box",
}


class CashAccountMigrator(BaseMigrator):
    """
    Migrate cash account data from MongoDB to PostgreSQL.

    Transforms the v1 cash account schema to v2 schema with
    proper account types and balance tracking.
    """

    entity_name = "cash_accounts"
    source_collection = "cash_accounts"
    target_table = "cash_accounts"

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
        """Prepare for account migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before cash accounts")
            self._tenant_id = tenant_mapping

    def _map_account_type(self, v1_type: str) -> str:
        """
        Map v1 account type to v2 enum value.

        Args:
            v1_type: v1 account type string

        Returns:
            v2 account type enum value
        """
        if not v1_type:
            return "cash_box"
        return V1_TO_V2_ACCOUNT_TYPES.get(v1_type.lower(), "cash_box")

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 cash account to v2 format.

        Args:
            mongo_record: MongoDB cash account document

        Returns:
            Transformed account record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))

        # Get creator ID from mapping
        created_by_id = None
        created_by = mongo_record.get("created_by")
        if created_by:
            created_by_id = self.id_mapper.get_mapping("users", self.object_id_to_str(created_by))

        # Get custodian ID from mapping
        custodian_id = None
        custodian = mongo_record.get("custodian_id")
        if custodian:
            custodian_id = self.id_mapper.get_mapping("users", self.object_id_to_str(custodian))

        # Map account type
        v1_type = mongo_record.get("account_type", "cash_register")
        account_type = self._map_account_type(v1_type)

        # Determine if this should be default account
        is_default = mongo_record.get("is_default", False)
        account_name = mongo_record.get("account_name") or mongo_record.get("name", "Main Cash Box")

        # Set mobile money details if applicable
        mobile_provider = None
        mobile_number = None
        mobile_name = None

        if account_type == "mobile_money":
            mobile_provider = mongo_record.get("mobile_money_provider", "M-Pesa")
            mobile_number = mongo_record.get("mobile_money_number") or mongo_record.get("account_number")
            mobile_name = mongo_record.get("mobile_money_account_name")

        return {
            "tenant_id": self._tenant_id,
            "name": self.truncate_string(account_name, 100),
            "account_type": account_type,
            "account_number": mongo_record.get("account_number") if account_type == "bank_account" else None,
            "custom_id": mongo_record.get("custom_id"),
            "description": mongo_record.get("description"),
            "currency": mongo_record.get("currency", "KES"),
            "initial_balance": self.safe_float(mongo_record.get("initial_balance", 0)),
            "current_balance": self.safe_float(mongo_record.get("current_balance", 0)),
            "bank_name": mongo_record.get("bank_name") if account_type == "bank_account" else None,
            "bank_branch": mongo_record.get("bank_branch") if account_type == "bank_account" else None,
            "swift_code": None,
            "mobile_money_provider": mobile_provider,
            "mobile_money_number": mobile_number,
            "mobile_money_account_name": mobile_name,
            "is_active": mongo_record.get("is_active", True),
            "is_default": is_default,
            "daily_limit": mongo_record.get("daily_limit"),
            "requires_approval": mongo_record.get("requires_approval", False),
            "custodian_id": custodian_id,
            "notes": mongo_record.get("notes"),
            "created_by": created_by_id,
            "updated_by": None,
            "created_at": self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow(),
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or datetime.utcnow(),
            "is_active_flag": True,
            "_mongo_id": mongo_id,
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate an account record.

        Args:
            record: Transformed account record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("name"):
            errors.append("Account name is required")
        if not record.get("account_type"):
            errors.append("Account type is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert account into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed account record
        """
        mongo_id = record.pop("_mongo_id")
        record.pop("is_active_flag", None)

        # Check if account already exists by name
        existing = await session.execute(
            "SELECT id FROM cash_accounts WHERE tenant_id = :tenant_id AND name = :name",
            {"tenant_id": record["tenant_id"], "name": record["name"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            account_id = existing_row[0]
            self.logger.debug(f"Account already exists: {record['name']} (ID: {account_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO cash_accounts (
                    tenant_id, name, account_type, account_number, custom_id,
                    description, currency, initial_balance, current_balance,
                    bank_name, bank_branch, swift_code, mobile_money_provider,
                    mobile_money_number, mobile_money_account_name, is_active,
                    is_default, daily_limit, requires_approval, custodian_id,
                    notes, created_by, updated_by, created_at, updated_at
                ) VALUES (
                    :tenant_id, :name, :account_type, :account_number, :custom_id,
                    :description, :currency, :initial_balance, :current_balance,
                    :bank_name, :bank_branch, :swift_code, :mobile_money_provider,
                    :mobile_money_number, :mobile_money_account_name, :is_active,
                    :is_default, :daily_limit, :requires_approval, :custodian_id,
                    :notes, :created_by, :updated_by, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            account_id = result.scalar()
            self.logger.debug(f"Created account: {record['name']} (ID: {account_id})")

        # Store ID mapping
        self.id_mapper.set_mapping("cash_accounts", mongo_id, account_id)


async def migrate_cash_accounts(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate cash accounts.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID

    Returns:
        MigrationResult
    """
    migrator = CashAccountMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
