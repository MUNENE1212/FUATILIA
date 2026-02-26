"""
Product Migration Script

Migrates product/item data from MongoDB to PostgreSQL.
Transforms v1 item schema to v2 product schema.
"""

import json
import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


class ProductMigrator(BaseMigrator):
    """
    Migrate product/item data from MongoDB to PostgreSQL.

    Transforms the v1 item schema to v2 product schema with
    proper category and supplier relationships.
    """

    entity_name = "products"
    source_collection = "items"
    target_table = "products"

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
        """Prepare for product migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before products")
            self._tenant_id = tenant_mapping

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a v1 item to v2 product format.

        Args:
            mongo_record: MongoDB item document

        Returns:
            Transformed product record for PostgreSQL
        """
        mongo_id = self.object_id_to_str(mongo_record.get("_id"))
        custom_id = mongo_record.get("custom_id", "")

        # Get category ID from mapping
        category_name = mongo_record.get("category", "")
        category_id = self.id_mapper.get_mapping("categories", category_name)

        # Get creator ID from mapping
        created_by_id = None
        created_by = mongo_record.get("created_by")
        if created_by:
            created_by_id = self.id_mapper.get_mapping("users", self.object_id_to_str(created_by))

        # Transform supplier prices to JSON
        supplier_prices = mongo_record.get("supplier_prices", [])
        supplier_prices_json = json.dumps(supplier_prices) if supplier_prices else None

        # Determine product status based on stock
        current_stock = self.safe_int(mongo_record.get("current_stock", 0))
        alert_threshold = self.safe_int(mongo_record.get("alert_threshold", 10))

        if current_stock <= 0:
            status = "out_of_stock"
        elif current_stock <= alert_threshold:
            status = "active"  # Active but low stock
        else:
            status = "active"

        return {
            "tenant_id": self._tenant_id,
            "name": self.truncate_string(mongo_record.get("name", ""), 255),
            "description": mongo_record.get("description"),
            "sku": custom_id,  # Use custom_id as SKU
            "barcode": None,
            "custom_id": custom_id,
            "category_id": category_id,
            "primary_supplier_id": None,  # Will be set when suppliers are migrated
            "buying_price": self.safe_float(mongo_record.get("buying_price", 0)),
            "selling_price": self.safe_float(mongo_record.get("selling_price", 0)),
            "wholesale_price": None,
            "current_stock": current_stock,
            "alert_threshold": alert_threshold,
            "reorder_quantity": alert_threshold * 2,  # Suggest reorder of 2x threshold
            "max_stock": None,
            "status": status,
            "is_active": True,
            "image_url": mongo_record.get("image_url"),
            "images": None,
            "weight": None,
            "length": None,
            "width": None,
            "height": None,
            "supplier_prices": supplier_prices_json,
            "product_metadata": None,
            "created_by": created_by_id,
            "updated_by": None,
            "created_at": self.parse_datetime(mongo_record.get("created_at")) or datetime.utcnow(),
            "updated_at": self.parse_datetime(mongo_record.get("updated_at")) or datetime.utcnow(),
            "is_active_flag": True,
            "_mongo_id": mongo_id,
        }

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a product record.

        Args:
            record: Transformed product record

        Returns:
            List of validation errors
        """
        errors = []

        if not record.get("name"):
            errors.append("Product name is required")
        if not record.get("custom_id"):
            errors.append("Custom ID/SKU is required")
        if record.get("selling_price") is None or record["selling_price"] < 0:
            errors.append("Valid selling price is required")

        return errors

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert product into PostgreSQL.

        Args:
            session: SQLAlchemy session
            record: Transformed product record
        """
        mongo_id = record.pop("_mongo_id")
        record.pop("is_active_flag", None)  # Remove helper field

        # Check if product already exists by custom_id
        existing = await session.execute(
            "SELECT id FROM products WHERE tenant_id = :tenant_id AND custom_id = :custom_id",
            {"tenant_id": record["tenant_id"], "custom_id": record["custom_id"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            product_id = existing_row[0]
            self.logger.debug(f"Product already exists: {record['custom_id']} (ID: {product_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO products (
                    tenant_id, name, description, sku, barcode, custom_id,
                    category_id, primary_supplier_id, buying_price, selling_price,
                    wholesale_price, current_stock, alert_threshold, reorder_quantity,
                    max_stock, status, is_active, image_url, images, weight, length,
                    width, height, supplier_prices, product_metadata, created_by,
                    updated_by, created_at, updated_at
                ) VALUES (
                    :tenant_id, :name, :description, :sku, :barcode, :custom_id,
                    :category_id, :primary_supplier_id, :buying_price, :selling_price,
                    :wholesale_price, :current_stock, :alert_threshold, :reorder_quantity,
                    :max_stock, :status, :is_active, :image_url, :images, :weight, :length,
                    :width, :height, :supplier_prices, :product_metadata, :created_by,
                    :updated_by, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            product_id = result.scalar()
            self.logger.debug(f"Created product: {record['name']} (ID: {product_id})")

        # Store ID mapping
        self.id_mapper.set_mapping("products", mongo_id, product_id)
        # Also store by custom_id for lookups
        if record.get("custom_id"):
            self.id_mapper.set_mapping("products_by_sku", record["custom_id"], product_id)


async def migrate_products(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate products.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID

    Returns:
        MigrationResult
    """
    migrator = ProductMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
