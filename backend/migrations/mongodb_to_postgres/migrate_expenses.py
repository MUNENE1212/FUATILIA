"""
Expense Migration Script

Migrates expense data from MongoDB to PostgreSQL.
Tracks business expenses with proper categorization.
"""

import logging
from datetime import datetime
from typing import Optional
import uuid

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


# Map v1 expense categories to v2 enum values
V1_TO_V2_EXPENSE_CATEGORIES = {
    "office_supplies": "supplies",
    "utilities": "utilities",
    "rent": "rent",
    "marketing": "marketing",
    "maintenance": "maintenance",
    "travel": "transport",
    "meals": "other",
    "other": "other",
    "salaries": "salaries",
    "insurance": "insurance",
    "taxes": "taxes",
    "transport": "transport",
    "supplies": "supplies",
}


class ExpenseMigrator(BaseMigrator):
    """
    Migrate expense data from MongoDB to PostgreSQL.

    Transforms the v1 expense schema to v2 schema with
    proper categorization and payment tracking.
    """

    entity_name = "expenses"
    source_collection = "expenses"
    target_table = "expenses"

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
        """Prepare for expense migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before expenses")
            self._tenant_id = tenant_mapping

        # Ensure we have organization_id
        if self._organization_id is None:
            org_mapping = self.id_mapper.get_mapping("organizations", "default")
            if org_mapping is None:
                raise ValueError("Organization must be migrated before expenses")
            self._organization_id = org_mapping

    def _map_category(self, v1_category: str) -> str:
        """
        Map v1 expense category to v2 enum value.

        Args:
            v1_category: v1 category string

        Returns:
            v2 category enum value
        """
        if not v1_category:
            return "other"
        return V1_TO_V2_EXPENSE_CATEGORIES.get(v1_category.lower(), "other")

    def _map_status(self, v1_status: str) -> str:
        """
        Map v1 expense status to v2 enum value.

        Args:
            v1_status: v1 status string

        Returns:
            v2 status enum value
        """
        mapping = {
            "pending": "pending",
            "approved": "paid",
            "rejected": "cancelled",
            "paid": "paid",
            "partial": "partially_paid",
            "cancelled": "cancelled",
        }
        return mapping.get(v1_status.lower(), "pending")

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 expense to v2 format.

        Args:
            mongo_record: MongoDB expense document

        Returns:
            Transformed expense record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))

        # Get recorder ID from mapping
        recorded_by = mongo_record.get("recorded_by")
        recorder_id = None
        if recorded_by:
            recorder_id = self.id_mapper.get_mapping("users", self.object_id_to_str(recorded_by))

        # Get approver ID from mapping
        approved_by = mongo_record.get("approved_by")
        approver_id = None
        if approved_by:
            approver_id = self.id_mapper.get_mapping("users", self.object_id_to_str(approved_by))

        # Generate expense number
        created_at = self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow()
        expense_number = f"EXP-{created_at.strftime('%Y%m%d')}-{mongo_id[:8].upper()}"

        # Determine payment amount and balance
        amount = self.safe_float(mongo_record.get("amount", 0))
        status = self._map_status(mongo_record.get("status", "pending"))
        paid_amount = amount if status == "paid" else 0
        balance_due = amount - paid_amount

        return {
            "tenant_id": self._tenant_id,
            "organization_id": self._organization_id,
            "expense_number": expense_number,
            "receipt_number": mongo_record.get("receipt_number"),
            "custom_id": mongo_id[:50] if mongo_id else None,
            "description": self.truncate_string(mongo_record.get("description", "Migrated expense"), 500),
            "category": self._map_category(mongo_record.get("category", "other")),
            "amount": amount,
            "vendor": self.truncate_string(mongo_record.get("vendor", ""), 255),
            "vendor_phone": None,
            "vendor_email": None,
            "payment_method": mongo_record.get("payment_method", "cash"),
            "payment_status": status,
            "paid_amount": paid_amount,
            "balance_due": balance_due,
            "paid_from_account_id": None,
            "expense_date": self.parse_datetime(mongo_record.get("created_at")) or created_at,
            "due_date": None,
            "recorded_by": recorder_id,
            "approved_by": approver_id,
            "receipt_url": None,
            "attachments": mongo_record.get("attachments"),
            "notes": mongo_record.get("notes"),
            "internal_notes": mongo_record.get("internal_notes"),
            "extended_extended_metadata": None,
            "created_at": created_at,
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or created_at,
            "is_active": True,
            "_mongo_id": mongo_id,
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate an expense record.

        Args:
            record: Transformed expense record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("expense_number"):
            errors.append("Expense number is required")
        if not record.get("description"):
            errors.append("Description is required")
        if record.get("amount") is None or record["amount"] <= 0:
            errors.append("Valid amount is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert expense into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed expense record
        """
        mongo_id = record.pop("_mongo_id")

        # Check if expense already exists
        existing = await session.execute(
            "SELECT id FROM expenses WHERE expense_number = :expense_number",
            {"expense_number": record["expense_number"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            expense_id = existing_row[0]
            self.logger.debug(f"Expense already exists: {record['expense_number']} (ID: {expense_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO expenses (
                    tenant_id, organization_id, expense_number, receipt_number, custom_id,
                    description, category, amount, vendor, vendor_phone, vendor_email,
                    payment_method, payment_status, paid_amount, balance_due,
                    paid_from_account_id, expense_date, due_date, recorded_by, approved_by,
                    receipt_url, attachments, notes, internal_notes, extended_extended_metadata,
                    created_at, updated_at, is_active
                ) VALUES (
                    :tenant_id, :organization_id, :expense_number, :receipt_number, :custom_id,
                    :description, :category, :amount, :vendor, :vendor_phone, :vendor_email,
                    :payment_method, :payment_status, :paid_amount, :balance_due,
                    :paid_from_account_id, :expense_date, :due_date, :recorded_by, :approved_by,
                    :receipt_url, :attachments, :notes, :internal_notes, :extended_extended_metadata,
                    :created_at, :updated_at, :is_active
                ) RETURNING id
                """,
                record,
            )
            expense_id = result.scalar()
            self.logger.debug(f"Created expense: {record['expense_number']} (ID: {expense_id})")

        # Store ID mapping
        self.id_mapper.set_mapping("expenses", mongo_id, expense_id)


async def migrate_expenses(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
    organization_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate expenses.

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
    migrator = ExpenseMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id, organization_id)
    return await migrator.migrate()
