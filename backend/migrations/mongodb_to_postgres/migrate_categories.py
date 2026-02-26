"""
Category Migration Script

Migrates product categories from MongoDB to PostgreSQL.
Creates category records from the approved categories used in v1.
"""

import logging
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator, IDMapper, MigrationResult


# Approved categories from v1 schema
V1_APPROVED_CATEGORIES = [
    ("Electronics", "ELE", "#3498db"),
    ("Clothing & Apparel", "CLA", "#9b59b6"),
    ("Footwear", "FTW", "#e74c3c"),
    ("Accessories", "ACC", "#f1c40f"),
    ("Home & Kitchen", "HNK", "#2ecc71"),
    ("Beauty & Personal Care", "BPC", "#e91e63"),
    ("Health & Wellness", "HNW", "#00bcd4"),
    ("Food & Beverages", "FNB", "#ff9800"),
    ("Office Supplies", "OFS", "#607d8b"),
    ("Automotive", "AUT", "#795548"),
]


class CategoryMigrator(BaseMigrator):
    """
    Migrate product categories from MongoDB to PostgreSQL.

    Since v1 uses a fixed set of categories, this creates those
    categories in PostgreSQL with proper codes and colors.
    """

    entity_name = "categories"
    source_collection = "items"  # Categories are embedded in items
    target_table = "categories"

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
        self._category_map: dict[str, int] = {}

    async def count_source(self) -> int:
        """
        Count unique categories in MongoDB.

        Returns:
            Number of unique categories
        """
        pipeline = [
            {"$group": {"_id": "$category"}},
            {"$count": "total"},
        ]

        async with self.mongo_conn.get_async_db() as db:
            result = await db[self.source_collection].aggregate(pipeline).to_list(length=1)
            if result:
                return result[0].get("total", len(V1_APPROVED_CATEGORIES))
        return len(V1_APPROVED_CATEGORIES)

    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform category data.

        Since categories are predefined, this returns data based on the
        category name in the item record.

        Args:
            mongo_record: MongoDB item document with category

        Returns:
            Category data for PostgreSQL
        """
        category_name = mongo_record.get("category")
        if not category_name:
            return None

        # Find matching predefined category
        code = category_name[:3].upper()
        color = "#3498db"  # Default color

        for name, c, col in V1_APPROVED_CATEGORIES:
            if name == category_name:
                code = c
                color = col
                break

        # Generate code from name if not found
        code = "".join(word[0].upper() for word in category_name.split())[:3]

        return {
            "tenant_id": self._tenant_id,
            "name": category_name,
            "description": f"Products in the {category_name} category",
            "code": code,
            "parent_id": None,
            "level": 0,
            "color": color,
            "icon": None,
            "image_url": None,
            "is_active": True,
            "display_order": 0,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "_category_name": category_name,  # For mapping storage
        }

    async def pre_migrate(self) -> None:
        """Prepare for category migration."""
        super().pre_migrate()

        # Ensure we have tenant_id
        if self._tenant_id is None:
            tenant_mapping = self.id_mapper.get_mapping("tenants", "default")
            if tenant_mapping is None:
                raise ValueError("Tenant must be migrated before categories")
            self._tenant_id = tenant_mapping

    async def migrate(self) -> MigrationResult:
        """
        Execute category migration.

        Creates categories based on unique values found in items,
        plus any predefined categories.

        Returns:
            MigrationResult with statistics
        """
        start_time = self._get_time()

        try:
            await self.pre_migrate()

            # Get unique categories from MongoDB
            unique_categories = await self._get_unique_categories()
            self.result.source_count = len(unique_categories)

            self.logger.info(f"Found {len(unique_categories)} unique categories")

            async with self.postgres_conn.get_async_session() as session:
                for category_name in unique_categories:
                    try:
                        # Transform and insert
                        record = self.transform_record({"category": category_name})
                        if record is None:
                            continue

                        if not self.config.dry_run:
                            await self._insert_record(session, record)
                        else:
                            self.logger.debug(f"[DRY RUN] Would insert category: {record}")

                        self.result.migrated_count += 1

                    except Exception as e:
                        self.handle_error(e, {"category": category_name})

            self.post_migrate()

        except Exception as e:
            self.logger.error(f"Category migration failed: {e}")
            self.result.add_error(str(e))
            raise

        finally:
            self.result.duration_seconds = self._get_time() - start_time

        return self.result

    async def _get_unique_categories(self) -> list[str]:
        """
        Get unique category names from MongoDB items.

        Returns:
            List of unique category names
        """
        pipeline = [
            {"$group": {"_id": "$category"}},
            {"$sort": {"_id": 1}},
        ]

        async with self.mongo_conn.get_async_db() as db:
            results = await db[self.source_collection].aggregate(pipeline).to_list(length=1000)
            return [r["_id"] for r in results if r["_id"]]

    async def _insert_record(self, session, record: dict) -> None:
        """
        Insert category if not exists.

        Args:
            session: SQLAlchemy session
            record: Category record
        """
        category_name = record.pop("_category_name")

        # Check if category already exists
        existing = await session.execute(
            "SELECT id FROM categories WHERE tenant_id = :tenant_id AND name = :name",
            {"tenant_id": record["tenant_id"], "name": record["name"]},
        )
        existing_row = existing.fetchone()

        if existing_row:
            category_id = existing_row[0]
            self.logger.debug(f"Category already exists: {record['name']} (ID: {category_id})")
        else:
            result = await session.execute(
                """
                INSERT INTO categories (
                    tenant_id, name, description, code, parent_id, level,
                    color, icon, image_url, is_active, display_order, created_at, updated_at
                ) VALUES (
                    :tenant_id, :name, :description, :code, :parent_id, :level,
                    :color, :icon, :image_url, :is_active, :display_order, :created_at, :updated_at
                ) RETURNING id
                """,
                record,
            )
            category_id = result.scalar()
            self.logger.debug(f"Created category: {record['name']} (ID: {category_id})")

        # Store mapping
        self._category_map[category_name] = category_id
        self.id_mapper.set_mapping("categories", category_name, category_id)

    @staticmethod
    def _get_time() -> float:
        """Get current time for duration calculation."""
        import time
        return time.time()


async def migrate_categories(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
    id_mapper: IDMapper,
    tenant_id: Optional[int] = None,
) -> MigrationResult:
    """
    Convenience function to migrate categories.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection
        id_mapper: ID mapper instance
        tenant_id: Optional tenant ID

    Returns:
        MigrationResult
    """
    migrator = CategoryMigrator(config, mongo_conn, postgres_conn, id_mapper, tenant_id)
    return await migrator.migrate()
