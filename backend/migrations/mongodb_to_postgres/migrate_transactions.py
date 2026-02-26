"""
Cash Transaction Migration Script

Migrates cash transaction data from MongoDB to PostgreSQL.
Tracks money movements with proper account relationships.
"""

import logging
from datetime import datetime
from typing import Optional
import uuid

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class CashTransactionMigrator(BaseMigrator):
    """
    Migrate cash transaction data from MongoDB to PostgreSQL.

    Transforms the v1 cash transaction schema to v2 schema with
    proper account relationships and transaction types.
    """

    entity_name = "cash_transactions"
    source_collection = "cash_transactions"
    target_table = "cash_transactions"

    def __init__(
        self,
        config: MigrationConfig,
        mongo_conn: MongoDBConnection,
        postgres_conn: PostgreSQLConnection,
        id_mapper: IDMapper,
        tenant_id: Optional[int] = None,
        organization_id: Optional[int] = None,
    ):
        super().__init__(config, mongo_conn, postgres_conn, id_mapper)
        self._tenant_id = tenant_id
        self._organization_id = organization_id

    async def pre_migrate(self) -> None:
        """Prepare for transaction migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before transactions")
            self._tenant_id = tenant_mapping

        # Ensure we have organization_id
        if self._organization_id is None:
            org_mapping = self.id_mapper.get_mapping("organizations", "default")
            if org_mapping is None:
                raise ValueError("Organization must be migrated before transactions")
            self._organization_id = org_mapping

    def _map_transaction_type(self, v1_type: str) -> str:
        """
        Map v1 transaction type to v2 enum value.

        Args:
            v1_type: v1 transaction type string

        Returns:
            v2 transaction type enum value
        """
        mapping = {
            "deposit": "deposit",
            "withdrawal": "withdrawal",
            "sale_deposit": "sale_deposit",
            "expense_payment": "expense_payment",
            "refund": "refund",
            "sale_cancellation": "sale_cancellation",
            "owner_withdrawal": "owner_withdrawal",
            "owner_deposit": "owner_deposit",
            "transfer": "transfer",
        }
        return mapping.get(v1_type.lower(), "deposit")

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 cash transaction to v2 format.

        Args:
            mongo_record: MongoDB cash transaction document

        Returns:
            Transformed transaction record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))

        # Get account ID from mapping
        account_id = mongo_record.get("account_id")
        pg_account_id = None
        if account_id:
            pg_account_id = self.id_mapper.get_mapping("cash_accounts", self.object_id_to_str(account_id))

        # Get recorder ID from mapping
        recorded_by = mongo_record.get("created_by") or mongo_record.get("recorded_by")
        recorder_id = None
        if recorded_by:
            recorder_id = self.id_mapper.get_mapping("users", self.object_id_to_str(recorded_by))

        # Get related sale ID
        related_sale_id = None
        # Note: v1 may not have direct sale linkage

        # Generate transaction number
        created_at = self.parse_datetime(mongo_record.get("created_at") or mongo_record.get("transaction_date")) or datetime.utcnow()
        txn_number = f"TXN-{created_at.strftime('%Y%m%d')}-{mongo_id[:8].upper()}"

        # Calculate balance change
        amount = self.safe_float(mongo_record.get("amount", 0))
        balance_before = self.safe_float(mongo_record.get("balance_before", 0))
        balance_after = self.safe_float(mongo_record.get("balance_after", balance_before + amount))

        return {
            "account_id": pg_account_id,
            "transaction_number": txn_number,
            "reference_number": mongo_record.get("reference_number"),
            "transaction_type": self._map_transaction_type(mongo_record.get("transaction_type", "deposit")),
            "amount": amount,
            "balance_before": balance_before,
            "balance_after": balance_after,
            "related_sale_id": related_sale_id,
            "related_expense_id": None,
            "transfer_to_account_id": None,
            "description": self.truncate_string(mongo_record.get("description", "Migrated transaction"), 500),
            "notes": mongo_record.get("notes"),
            "transaction_date": created_at,
            "recorded_by": recorder_id,
            "receipt_url": None,
            "extended_extended_metadata": mongo_record.get("extended_metadata"),
            "created_at": created_at,
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or created_at,
            "is_active": True,
            "_mongo_id": mongo_id,
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a transaction record.

        Args:
            record: Transformed transaction record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("transaction_number"):
            errors.append("Transaction number is required")
        if record.get("amount") is None:
            errors.append("Amount is required")
        if not record.get("account_id"):
            errors.append("Account ID is required - transaction will be linked to default account")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert transaction into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed transaction record
        """
        mongo_id = record.pop("_mongo_id")

        # Handle missing account_id - link to default account
        if not record.get("account_id"):
            # Get default cash account
            default_account = await session.execute(
                "SELECT id FROM cash_accounts WHERE tenant_id = :tenant_id AND is_default = TRUE LIMIT 1",
                {"tenant_id": self._tenant_id},
            )
            default_row = default_account.fetchone()
            if default_row:
                record["account_id"] = default_row[0]
            else:
                self.logger.warning(f"No default account found for transaction {mongo_id}")
                self.result.skipped_count += 1
                return

        # Check if transaction already exists
        existing = await session.execute(
            "SELECT id FROM cash_transactions WHERE transaction_number = :transaction_number",
            {"transaction_number": record["transaction_number"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            txn_id = existing_row[0]
            self.logger.debug(f"Transaction already exists: {record['transaction_number']} (ID: {txn_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO cash_transactions (
                    account_id, transaction_number, reference_number, transaction_type,
                    amount, balance_before, balance_after, related_sale_id, related_expense_id,
                    transfer_to_account_id, description, notes, transaction_date, recorded_by,
                    receipt_url, extended_extended_metadata, created_at, updated_at, is_active
                ) VALUES (
                    :account_id, :transaction_number, :reference_number, :transaction_type,
                    :amount, :balance_before, :balance_after, :related_sale_id, :related_expense_id,
                    :transfer_to_account_id, :description, :notes, :transaction_date, :recorded_by,
                    :receipt_url, :extended_extended_metadata, :created_at, :updated_at, :is_active
                ) RETURNING id
                """,
                record,
            )
            txn_id = result.scalar()
            self.logger.debug(f"Created transaction: {record['transaction_number']} (ID: {txn_id})")

        # Store ID mapping
        self.id_mapper.set_mapping("cash_transactions", mongo_id, txn_id)


async def migrate_transactions(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
    organization_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate cash transactions.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID
        organization_id: Optional organization ID

    Returns:
        MigrationResult
    """
    migrator = CashTransactionMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id, organization_id)
    return await migrator.migrate()
