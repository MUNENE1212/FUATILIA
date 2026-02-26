"""
Sales Migration Script

Migrates sales data from MongoDB to PostgreSQL.
Handles sales with line items, payments, and split payments.
"""

import json
import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class SaleMigrator(BaseMigrator):
    """
    Migrate sales data from MongoDB to PostgreSQL.

    Transforms the v1 sale schema to v2 schema with proper
    relationships and payment tracking.
    """

    entity_name = "sales"
    source_collection = "sales"
    target_table = "sales"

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
        """Prepare for sales migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before sales")
            self._tenant_id = tenant_mapping

        # Ensure we have organization_id
        if self._organization_id is None:
            org_mapping = self.id_mapper.get_mapping("organizations", "default")
            if org_mapping is None:
                raise ValueError("Organization must be migrated before sales")
            self._organization_id = org_mapping

    def _map_payment_method(self, v1_method: str) -> str:
        """
        Map v1 payment method to v2 enum value.

        Args:
            v1_method: v1 payment method string

        Returns:
            v2 payment method enum value
        """
        mapping = {
            "cash": "cash",
            "mpesa": "mpesa",
            "credit": "credit",
            "split_mpesa_cash": "mixed",
            "card": "card",
            "bank_transfer": "bank_transfer",
        }
        return mapping.get(v1_method.lower(), "cash")

    def _map_sale_status(self, mongo_record: dict) -> str:
        """
        Determine sale status from v1 record.

        Args:
            mongo_record: MongoDB sale document

        Returns:
            Status string
        """
        # v1 doesn't have explicit status, infer from payment
        payment_method = mongo_record.get("payment_method", "cash")
        mpesa_verified = mongo_record.get("mpesa_verified", False)

        if payment_method == "credit":
            return "completed"  # Credit sales are completed
        elif payment_method == "mpesa" and not mpesa_verified:
            return "pending"  # Unverified M-Pesa
        else:
            return "completed"

    def _map_payment_status(self, mongo_record: dict) -> str:
        """
        Determine payment status from v1 record.

        Args:
            mongo_record: MongoDB sale document

        Returns:
            Payment status string
        """
        payment_method = mongo_record.get("payment_method", "cash")

        if payment_method == "credit":
            return "pending"
        else:
            return "paid"

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 sale to v2 format.

        Args:
            mongo_record: MongoDB sale document

        Returns:
            Transformed sale record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))

        # Get cashier ID from mapping
        processed_by = mongo_record.get("processed_by")
        cashier_id = None
        cashier_name = "Unknown"
        if processed_by:
            cashier_id = self.id_mapper.get_mapping("users", self.object_id_to_str(processed_by))
            # Could look up name from users mapping if stored

        # Get customer info
        customer_name = mongo_record.get("customer_name", "Walk-in Customer")
        customer_id = None
        debtor_id = mongo_record.get("debtor_id")
        if debtor_id:
            customer_id = self.id_mapper.get_mapping("customers_by_code", debtor_id)

        # Handle split payment details
        split_details = None
        if mongo_record.get("payment_method") == "split_mpesa_cash":
            split_details = json.dumps({
                "mpesa_amount": self.safe_float(mongo_record.get("mpesa_amount", 0)),
                "cash_amount": self.safe_float(mongo_record.get("cash_amount", 0)),
                "change_amount": self.safe_float(mongo_record.get("change_amount", 0)),
            })

        # Generate sale number
        created_at = self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow()
        sale_number = f"SALE-{created_at.strftime('%Y%m%d')}-{mongo_id[:8].upper()}"

        return {
            "tenant_id": self._tenant_id,
            "organization_id": self._organization_id,
            "sale_number": sale_number,
            "custom_id": mongo_id[:50] if mongo_id else None,
            "customer_id": customer_id,
            "customer_name": self.truncate_string(customer_name, 255),
            "customer_phone": None,
            "subtotal": self.safe_float(mongo_record.get("total_amount", 0)),
            "discount_percentage": self.safe_float(mongo_record.get("discount_percentage", 0)),
            "discount_amount": self.safe_float(mongo_record.get("discount_amount", 0)),
            "tax_amount": 0,
            "total_amount": self.safe_float(mongo_record.get("total_amount", 0)),
            "final_amount": self.safe_float(mongo_record.get("final_amount", 0)),
            "payment_method": self._map_payment_method(mongo_record.get("payment_method", "cash")),
            "payment_status": self._map_payment_status(mongo_record),
            "mpesa_reference": mongo_record.get("mpesa_reference"),
            "mpesa_phone": None,
            "split_payment_details": split_details,
            "status": self._map_sale_status(mongo_record),
            "cashier_id": cashier_id,
            "cashier_name": self.truncate_string(cashier_name, 255),
            "terminal_id": None,
            "register_name": None,
            "sale_date": created_at,
            "notes": None,
            "internal_notes": None,
            "extended_extended_metadata": None,
            "is_active": True,
            "created_at": created_at,
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or created_at,
            "_mongo_id": mongo_id,
            "_items": mongo_record.get("items", []),
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a sale record.

        Args:
            record: Transformed sale record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("sale_number"):
            errors.append("Sale number is required")
        if record.get("final_amount") is None:
            errors.append("Final amount is required")
        if not record.get("cashier_id"):
            errors.append("Cashier ID is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert sale and its items into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed sale record
        """
        mongo_id = record.pop("_mongo_id")
        items = record.pop("_items", [])

        # Check if sale already exists
        existing = await session.execute(
            "SELECT id FROM sales WHERE sale_number = :sale_number",
            {"sale_number": record["sale_number"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            sale_id = existing_row[0]
            self.logger.debug(f"Sale already exists: {record['sale_number']} (ID: {sale_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO sales (
                    tenant_id, organization_id, sale_number, custom_id, customer_id,
                    customer_name, customer_phone, subtotal, discount_percentage,
                    discount_amount, tax_amount, total_amount, final_amount,
                    payment_method, payment_status, mpesa_reference, mpesa_phone,
                    split_payment_details, status, cashier_id, cashier_name,
                    terminal_id, register_name, sale_date, notes, internal_notes,
                    extended_extended_metadata, is_active, created_at, updated_at
                ) VALUES (
                    :tenant_id, :organization_id, :sale_number, :custom_id, :customer_id,
                    :customer_name, :customer_phone, :subtotal, :discount_percentage,
                    :discount_amount, :tax_amount, :total_amount, :final_amount,
                    :payment_method, :payment_status, :mpesa_reference, :mpesa_phone,
                    :split_payment_details, :status, :cashier_id, :cashier_name,
                    :terminal_id, :register_name, :sale_date, :notes, :internal_notes,
                    :extended_extended_metadata, :is_active, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            sale_id = result.scalar()
            self.logger.debug(f"Created sale: {record['sale_number']} (ID: {sale_id})")

            # Insert sale items
            await self._insert_sale_items(session, sale_id, items)

        # Store ID mapping
        self.id_mapper.set_mapping("sales", mongo_id, sale_id)

    async def _insert_sale_items(self, session, sale_id: int, items: list) -> None:
        """
        Insert sale line items.

        Args:
            session: SQLAlchemy session
            sale_id: PostgreSQL sale ID
            items: List of sale items from MongoDB
        """
        for item in items:
            item_id = item.get("item_id")
            product_id = None

            if item_id:
                product_id = self.id_mapper.get_mapping("products", self.object_id_to_str(item_id))

            # Fallback to looking up by name or SKU
            if not product_id:
                product_id = self.id_mapper.get_mapping("products_by_sku", item.get("item_id", ""))

            # Insert sale item
            await session.execute(
                """
                INSERT INTO sale_items (
                    sale_id, product_id, product_name, product_sku, custom_id,
                    quantity, unit_price, buying_price, discount_percentage,
                    discount_amount, subtotal, total, stock_before, stock_after,
                    created_at, updated_at, is_active
                ) VALUES (
                    :sale_id, :product_id, :product_name, :product_sku, :custom_id,
                    :quantity, :unit_price, :buying_price, :discount_percentage,
                    :discount_amount, :subtotal, :total, :stock_before, :stock_after,
                    NOW(), NOW(), TRUE
                )
                """,
                {
                    "sale_id": sale_id,
                    "product_id": product_id,
                    "product_name": self.truncate_string(item.get("item_name", "Unknown"), 255),
                    "product_sku": None,
                    "custom_id": self.object_id_to_str(item.get("item_id")) if item.get("item_id") else None,
                    "quantity": self.safe_int(item.get("quantity", 1)),
                    "unit_price": self.safe_float(item.get("unit_price", 0)),
                    "buying_price": 0,  # Not tracked in v1 sale items
                    "discount_percentage": 0,
                    "discount_amount": 0,
                    "subtotal": self.safe_float(item.get("total_price", 0)),
                    "total": self.safe_float(item.get("total_price", 0)),
                    "stock_before": 0,
                    "stock_after": 0,
                },
            )


async def migrate_sales(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
    organization_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate sales.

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
    migrator = SaleMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id, organization_id)
    return await migrator.migrate()
