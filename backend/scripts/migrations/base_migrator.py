"""
Base Migration Infrastructure
MongoDB to PostgreSQL data migration with validation and rollback
"""

import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from pymongo import MongoClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from python_dotenv import load_dotenv
import os

from app.shared.database import async_session_maker
from app.core.logger import get_logger

logger = get_logger(__name__)


class BaseMigrator:
    """
    Base class for MongoDB to PostgreSQL migrations
    Provides common functionality for all migrations
    """

    def __init__(self):
        """Initialize migrator with database connections"""
        # Load environment
        load_dotenv()

        # MongoDB connection
        self.mongo_client = MongoClient(os.getenv('MONGODB_URL'))
        self.mongo_db = self.mongo_client[os.getenv('MONGO_DB_NAME')]

        # PostgreSQL session factory
        self.pg_session_factory = async_session_maker

        # Migration statistics
        self.stats = {
            'total_source': 0,
            'migrated': 0,
            'skipped': 0,
            'failed': 0,
            'errors': []
        }

        # Default tenant and organization (will be created during migration)
        self.tenant_id = None
        self.organization_id = None

    async def get_postgres_session(self) -> AsyncSession:
        """Get a PostgreSQL async session"""
        return self.pg_session_factory()

    async def close(self):
        """Close database connections"""
        self.mongo_client.close()

    def log_progress(self, message: str, level: str = "info"):
        """Log migration progress"""
        log_func = getattr(logger, level, logger.info)
        log_func("migration_progress", message=message, stats=self.stats)

    async def get_or_create_default_tenant(self) -> int:
        """
        Get or create the default tenant for migrated data
        Returns tenant_id
        """
        from app.modules.tenant.models import Tenant

        async with self.get_postgres_session() as session:
            # Try to find existing default tenant
            result = await session.execute(
                select(Tenant).where(Tenant.slug == "default")
            )
            tenant = result.scalar_one_or_none()

            if tenant:
                self.log_progress(f"Using existing default tenant: {tenant.name}")
                self.tenant_id = tenant.id
                return tenant.id

            # Create default tenant
            tenant = Tenant(
                name="Default Tenant",
                slug="default",
                plan="pro",
                subscription_status="active",
                max_users=100,
                max_storage_gb=100
            )

            session.add(tenant)
            await session.commit()
            await session.refresh(tenant)

            self.log_progress(f"Created default tenant: {tenant.name} (ID: {tenant.id})")
            self.tenant_id = tenant.id
            return tenant.id

    async def get_or_create_default_organization(self) -> int:
        """
        Get or create the default organization for migrated data
        Returns organization_id
        """
        from app.modules.tenant.models import Organization

        async with self.get_postgres_session() as session:
            # Ensure we have tenant_id
            if not self.tenant_id:
                await self.get_or_create_default_tenant()

            # Try to find existing default organization
            result = await session.execute(
                select(Organization).where(
                    Organization.tenant_id == self.tenant_id,
                    Organization.code == "DEFAULT"
                )
            )
            org = result.scalar_one_or_none()

            if org:
                self.log_progress(f"Using existing default organization: {org.name}")
                self.organization_id = org.id
                return org.id

            # Create default organization
            org = Organization(
                tenant_id=self.tenant_id,
                name="Default Organization",
                code="DEFAULT",
                currency="KES",
                timezone="Africa/Nairobi",
                fiscal_year_start=1,
                fiscal_year_end=12
            )

            session.add(org)
            await session.commit()
            await session.refresh(org)

            self.log_progress(f"Created default organization: {org.name} (ID: {org.id})")
            self.organization_id = org.id
            return org.id

    def get_mongo_collection(self, collection_name: str):
        """Get a MongoDB collection"""
        return self.mongo_db[collection_name]

    async def count_mongo_documents(self, collection_name: str) -> int:
        """Count documents in MongoDB collection"""
        collection = self.get_mongo_collection(collection_name)
        return collection.count_documents({})

    async def migrate(
        self,
        collection_name: str,
        transform_func: callable,
        create_func: callable
    ):
        """
        Generic migration method

        Args:
            collection_name: MongoDB collection name
            transform_func: Function to transform MongoDB doc to PostgreSQL dict
            create_func: Function to create PostgreSQL record
        """
        self.log_progress(f"Starting migration: {collection_name}")

        # Count source documents
        self.stats['total_source'] = await self.count_mongo_documents(collection_name)
        self.log_progress(f"Found {self.stats['total_source']} documents in {collection_name}")

        # Get collection cursor
        collection = self.get_mongo_collection(collection_name)

        # Migrate each document
        async with self.get_postgres_session() as session:
            for idx, mongo_doc in enumerate(collection.find(), 1):
                try:
                    # Transform document
                    pg_data = await transform_func(mongo_doc)

                    # Create PostgreSQL record
                    await create_func(session, pg_data)

                    self.stats['migrated'] += 1

                    # Progress logging every 10 documents
                    if idx % 10 == 0:
                        self.log_progress(
                            f"Progress: {idx}/{self.stats['total_source']} documents migrated"
                        )

                except Exception as e:
                    self.stats['failed'] += 1
                    error_msg = f"Failed to migrate document {mongo_doc.get('_id')}: {str(e)}"
                    self.stats['errors'].append(error_msg)
                    logger.error("migration_error", doc_id=str(mongo_doc.get('_id')), error=str(e))

            # Commit all changes
            await session.commit()

        self.log_progress(f"Completed migration: {collection_name}")
        return self.stats

    async def validate_migration(
        self,
        collection_name: str,
        model_class: type,
        expected_count: Optional[int] = None
    ) -> bool:
        """
        Validate that migration was successful

        Args:
            collection_name: Original MongoDB collection name
            model_class: PostgreSQL model class
            expected_count: Expected number of records (defaults to source count)

        Returns:
            bool: True if validation passed
        """
        async with self.get_postgres_session() as session:
            # Count PostgreSQL records
            result = await session.execute(select(model_class))
            pg_count = len(result.all())

            # Get expected count
            if expected_count is None:
                expected_count = await self.count_mongo_documents(collection_name)

            self.log_progress(
                f"Validation: {collection_name} - "
                f"MongoDB: {expected_count}, PostgreSQL: {pg_count}"
            )

            if pg_count != expected_count:
                logger.error(
                    "validation_failed",
                    collection=collection_name,
                    expected=expected_count,
                    actual=pg_count
                )
                return False

            return True

    async def rollback(self, model_class: type):
        """
        Rollback migrated data (delete all records from model)

        Args:
            model_class: PostgreSQL model class to rollback
        """
        async with self.get_postgres_session() as session:
            await session.execute(select(model_class).delete())
            await session.commit()
            self.log_progress(f"Rolled back all data from {model_class.__tablename__}")
