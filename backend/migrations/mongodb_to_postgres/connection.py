"""
Database Connection Management

Provides connection handlers for both MongoDB (source) and PostgreSQL (target).
Supports both synchronous and asynchronous operations.
"""

import asyncio
import logging
from contextlib import asynccontextmanager, contextmanager
from typing import Optional, Any, AsyncGenerator, Generator

from .config import MigrationConfig


class MongoDBConnection:
    """
    MongoDB connection handler for reading source data.

    Uses Motor for async operations and PyMongo for sync operations.
    """

    def __init__(self, config: MigrationConfig):
        """
        Initialize MongoDB connection handler.

        Args:
            config: Migration configuration instance
        """
        self.config = config
        self.logger = logging.getLogger("migration.mongodb")
        self._async_client = None
        self._sync_client = None
        self._database = None

    @property
    def database_name(self) -> str:
        """Get the MongoDB database name."""
        return self.config.mongodb_db_name

    async def connect_async(self) -> None:
        """
        Establish async connection to MongoDB.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            from motor.motor_asyncio import AsyncIOMotorClient

            self._async_client = AsyncIOMotorClient(
                self.config.mongodb_url,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
            )
            # Test connection
            await self._async_client.admin.command("ping")
            self._database = self._async_client[self.database_name]
            self.logger.info(f"Connected to MongoDB: {self.config.mongodb_db_name}")
        except ImportError:
            self.logger.error("Motor library not installed. Install with: pip install motor")
            raise
        except Exception as e:
            self.logger.error(f"Failed to connect to MongoDB: {e}")
            raise ConnectionError(f"MongoDB connection failed: {e}")

    def connect_sync(self) -> None:
        """
        Establish synchronous connection to MongoDB.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            from pymongo import MongoClient
            from pymongo.server_api import ServerApi

            self._sync_client = MongoClient(
                self.config.mongodb_url,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                server_api=ServerApi("1"),
            )
            # Test connection
            self._sync_client.admin.command("ping")
            self._database = self._sync_client[self.database_name]
            self.logger.info(f"Connected to MongoDB (sync): {self.config.mongodb_db_name}")
        except ImportError:
            self.logger.error("PyMongo library not installed. Install with: pip install pymongo")
            raise
        except Exception as e:
            self.logger.error(f"Failed to connect to MongoDB: {e}")
            raise ConnectionError(f"MongoDB connection failed: {e}")

    async def disconnect_async(self) -> None:
        """Close async MongoDB connection."""
        if self._async_client:
            self._async_client.close()
            self._async_client = None
            self._database = None
            self.logger.info("Disconnected from MongoDB (async)")

    def disconnect_sync(self) -> None:
        """Close sync MongoDB connection."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None
            self._database = None
            self.logger.info("Disconnected from MongoDB (sync)")

    @asynccontextmanager
    async def get_async_db(self) -> AsyncGenerator[Any, None]:
        """
        Async context manager for MongoDB database access.

        Yields:
            Motor async database instance

        Example:
            async with mongo_conn.get_async_db() as db:
                users = await db.users.find().to_list(length=100)
        """
        await self.connect_async()
        try:
            yield self._database
        finally:
            await self.disconnect_async()

    @contextmanager
    def get_sync_db(self) -> Generator[Any, None, None]:
        """
        Sync context manager for MongoDB database access.

        Yields:
            PyMongo database instance

        Example:
            with mongo_conn.get_sync_db() as db:
                users = list(db.users.find())
        """
        self.connect_sync()
        try:
            yield self._database
        finally:
            self.disconnect_sync()

    async def count_documents_async(self, collection: str, query: Optional[dict] = None) -> int:
        """
        Count documents in a MongoDB collection.

        Args:
            collection: Collection name
            query: Optional filter query

        Returns:
            Number of matching documents
        """
        async with self.get_async_db() as db:
            return await db[collection].count_documents(query or {})

    def count_documents_sync(self, collection: str, query: Optional[dict] = None) -> int:
        """
        Count documents in a MongoDB collection (synchronous).

        Args:
            collection: Collection name
            query: Optional filter query

        Returns:
            Number of matching documents
        """
        with self.get_sync_db() as db:
            return db[collection].count_documents(query or {})

    async def find_batch_async(
        self,
        collection: str,
        query: Optional[dict] = None,
        batch_size: Optional[int] = None,
        projection: Optional[dict] = None,
        sort: Optional[list] = None,
    ) -> AsyncGenerator[list[dict], None]:
        """
        Find documents in batches (async generator).

        Args:
            collection: Collection name
            query: Optional filter query
            batch_size: Number of documents per batch
            projection: Optional field projection
            sort: Optional sort specification

        Yields:
            Lists of documents in batches

        Example:
            async for batch in mongo_conn.find_batch_async("users", batch_size=100):
                process_batch(batch)
        """
        batch_size = batch_size or self.config.batch_size
        query = query or {}

        async with self.get_async_db() as db:
            cursor = db[collection].find(query, projection=projection)
            if sort:
                cursor = cursor.sort(sort)

            batch = []
            async for doc in cursor:
                batch.append(doc)
                if len(batch) >= batch_size:
                    yield batch
                    batch = []

            # Yield remaining documents
            if batch:
                yield batch

    def find_all_sync(
        self,
        collection: str,
        query: Optional[dict] = None,
        projection: Optional[dict] = None,
        sort: Optional[list] = None,
    ) -> list[dict]:
        """
        Find all documents (synchronous).

        Args:
            collection: Collection name
            query: Optional filter query
            projection: Optional field projection
            sort: Optional sort specification

        Returns:
            List of all matching documents
        """
        with self.get_sync_db() as db:
            cursor = db[collection].find(query or {}, projection=projection)
            if sort:
                cursor = cursor.sort(sort)
            return list(cursor)


class PostgreSQLConnection:
    """
    PostgreSQL connection handler for writing migrated data.

    Uses SQLAlchemy with asyncpg for async operations.
    """

    def __init__(self, config: MigrationConfig):
        """
        Initialize PostgreSQL connection handler.

        Args:
            config: Migration configuration instance
        """
        self.config = config
        self.logger = logging.getLogger("migration.postgres")
        self._async_engine = None
        self._sync_engine = None
        self._async_session_factory = None
        self._sync_session_factory = None

    async def connect_async(self) -> None:
        """
        Establish async connection to PostgreSQL.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

            self._async_engine = create_async_engine(
                self.config.async_postgres_url,
                echo=False,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
            )
            self._async_session_factory = async_sessionmaker(
                self._async_engine,
                expire_on_commit=False,
            )

            # Test connection
            async with self._async_engine.connect() as conn:
                await conn.execute("SELECT 1")

            self.logger.info(f"Connected to PostgreSQL: {self.config.postgres_db}")
        except ImportError:
            self.logger.error("SQLAlchemy async libraries not installed")
            raise
        except Exception as e:
            self.logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise ConnectionError(f"PostgreSQL connection failed: {e}")

    def connect_sync(self) -> None:
        """
        Establish synchronous connection to PostgreSQL.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker

            self._sync_engine = create_engine(
                self.config.postgres_url,
                echo=False,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
            )
            self._sync_session_factory = sessionmaker(
                self._sync_engine,
                expire_on_commit=False,
            )

            # Test connection
            with self._sync_engine.connect() as conn:
                conn.execute("SELECT 1")

            self.logger.info(f"Connected to PostgreSQL (sync): {self.config.postgres_db}")
        except ImportError:
            self.logger.error("SQLAlchemy not installed. Install with: pip install sqlalchemy psycopg2-binary")
            raise
        except Exception as e:
            self.logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise ConnectionError(f"PostgreSQL connection failed: {e}")

    async def disconnect_async(self) -> None:
        """Close async PostgreSQL connection."""
        if self._async_engine:
            await self._async_engine.dispose()
            self._async_engine = None
            self._async_session_factory = None
            self.logger.info("Disconnected from PostgreSQL (async)")

    def disconnect_sync(self) -> None:
        """Close sync PostgreSQL connection."""
        if self._sync_engine:
            self._sync_engine.dispose()
            self._sync_engine = None
            self._sync_session_factory = None
            self.logger.info("Disconnected from PostgreSQL (sync)")

    @asynccontextmanager
    async def get_async_session(self) -> AsyncGenerator[Any, None]:
        """
        Async context manager for PostgreSQL session.

        Yields:
            SQLAlchemy async session

        Example:
            async with pg_conn.get_async_session() as session:
                session.add(new_record)
                await session.commit()
        """
        if not self._async_session_factory:
            await self.connect_async()

        session = self._async_session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    @contextmanager
    def get_sync_session(self) -> Generator[Any, None, None]:
        """
        Sync context manager for PostgreSQL session.

        Yields:
            SQLAlchemy sync session

        Example:
            with pg_conn.get_sync_session() as session:
                session.add(new_record)
                session.commit()
        """
        if not self._sync_session_factory:
            self.connect_sync()

        session = self._sync_session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    async def execute_async(self, sql: str, params: Optional[dict] = None) -> Any:
        """
        Execute raw SQL asynchronously.

        Args:
            sql: SQL statement to execute
            params: Optional parameters

        Returns:
            Execution result
        """
        async with self.get_async_session() as session:
            result = await session.execute(sql, params or {})
            return result

    def execute_sync(self, sql: str, params: Optional[dict] = None) -> Any:
        """
        Execute raw SQL synchronously.

        Args:
            sql: SQL statement to execute
            params: Optional parameters

        Returns:
            Execution result
        """
        with self.get_sync_session() as session:
            result = session.execute(sql, params or {})
            return result

    async def table_exists_async(self, table_name: str) -> bool:
        """
        Check if a table exists in PostgreSQL.

        Args:
            table_name: Name of the table to check

        Returns:
            True if table exists
        """
        sql = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name = :table_name
            )
        """
        async with self.get_async_session() as session:
            result = await session.execute(sql, {"table_name": table_name})
            return result.scalar()

    async def count_rows_async(self, table_name: str, where: Optional[str] = None) -> int:
        """
        Count rows in a PostgreSQL table.

        Args:
            table_name: Name of the table
            where: Optional WHERE clause (without 'WHERE' keyword)

        Returns:
            Number of rows
        """
        sql = f"SELECT COUNT(*) FROM {table_name}"
        if where:
            sql += f" WHERE {where}"

        async with self.get_async_session() as session:
            result = await session.execute(sql)
            return result.scalar()

    def count_rows_sync(self, table_name: str, where: Optional[str] = None) -> int:
        """
        Count rows in a PostgreSQL table (synchronous).

        Args:
            table_name: Name of the table
            where: Optional WHERE clause (without 'WHERE' keyword)

        Returns:
            Number of rows
        """
        sql = f"SELECT COUNT(*) FROM {table_name}"
        if where:
            sql += f" WHERE {where}"

        with self.get_sync_session() as session:
            result = session.execute(sql)
            return result.scalar()

    async def truncate_table_async(self, table_name: str, cascade: bool = False) -> None:
        """
        Truncate a PostgreSQL table.

        Args:
            table_name: Name of the table to truncate
            cascade: Whether to truncate dependent tables
        """
        sql = f"TRUNCATE TABLE {table_name}"
        if cascade:
            sql += " CASCADE"

        if not self.config.dry_run:
            async with self.get_async_session() as session:
                await session.execute(sql)
                self.logger.info(f"Truncated table: {table_name}")
        else:
            self.logger.info(f"[DRY RUN] Would truncate table: {table_name}")
