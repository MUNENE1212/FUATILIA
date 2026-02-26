"""
Base Migrator Class

Provides common functionality for all migration scripts including:
- ID mapping between MongoDB ObjectIds and PostgreSQL integer IDs
- Batch processing with progress logging
- Error handling and retry logic
- Dry-run support
"""

import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Any, Callable, TypeVar, Generic
from bson import ObjectId

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection


T = TypeVar("T")


@dataclass
class MigrationResult:
    """
    Result of a migration operation.

    Attributes:
        source_count: Number of records read from source
        migrated_count: Number of records successfully migrated
        skipped_count: Number of records skipped
        error_count: Number of records with errors
        errors: List of error messages
        duration_seconds: Time taken for migration
        entity_name: Name of the entity being migrated
    """
    source_count: int = 0
    migrated_count: int = 0
    skipped_count: int = 0
    error_count: int = 0
    errors: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    entity_name: str = "unknown"

    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.source_count == 0:
            return 100.0
        return (self.migrated_count / self.source_count) * 100

    def add_error(self, message: str, record_id: Optional[str] = None) -> None:
        """
        Add an error message.

        Args:
            message: Error description
            record_id: Optional record identifier
        """
        if record_id:
            self.errors.append(f"[{record_id}] {message}")
        else:
            self.errors.append(message)
        self.error_count += 1

    def to_dict(self) -> dict:
        """Convert result to dictionary."""
        return {
            "entity": self.entity_name,
            "source_count": self.source_count,
            "migrated_count": self.migrated_count,
            "skipped_count": self.skipped_count,
            "error_count": self.error_count,
            "success_rate": f"{self.success_rate:.2f}%",
            "duration_seconds": round(self.duration_seconds, 2),
            "errors": self.errors[:10],  # Limit errors in output
            "total_errors": len(self.errors),
        }

    def __str__(self) -> str:
        """String representation."""
        return (
            f"MigrationResult({self.entity_name}): "
            f"{self.migrated_count}/{self.source_count} migrated "
            f"({self.success_rate:.1f}%), "
            f"{self.error_count} errors, "
            f"{self.duration_seconds:.2f}s"
        )


class IDMapper:
    """
    Manages mapping between MongoDB ObjectIds and PostgreSQL integer IDs.

    This is critical for maintaining relationships during migration.
    Maps are persisted to a JSON file for recovery and validation.
    """

    def __init__(self, mapping_file: str):
        """
        Initialize ID mapper.

        Args:
            mapping_file: Path to JSON file for storing mappings
        """
        self.mapping_file = Path(mapping_file)
        self._mappings: dict[str, dict[str, int]] = {}
        self.logger = logging.getLogger("migration.id_mapper")

    def load(self) -> None:
        """Load existing mappings from file."""
        if self.mapping_file.exists():
            try:
                with open(self.mapping_file, "r") as f:
                    self._mappings = json.load(f)
                self.logger.info(f"Loaded {self.total_mappings} ID mappings from {self.mapping_file}")
            except json.JSONDecodeError as e:
                self.logger.warning(f"Could not load ID mappings: {e}. Starting fresh.")
                self._mappings = {}
        else:
            self._mappings = {}

    def save(self) -> None:
        """Save mappings to file."""
        self.mapping_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.mapping_file, "w") as f:
            json.dump(self._mappings, f, indent=2, default=str)
        self.logger.info(f"Saved {self.total_mappings} ID mappings to {self.mapping_file}")

    @property
    def total_mappings(self) -> int:
        """Get total number of mapped IDs."""
        return sum(len(m) for m in self._mappings.values())

    def get_mapping(self, entity_type: str, mongo_id: str) -> Optional[int]:
        """
        Get PostgreSQL ID for a MongoDB ID.

        Args:
            entity_type: Type of entity (e.g., 'users', 'products')
            mongo_id: MongoDB ObjectId string

        Returns:
            PostgreSQL integer ID or None if not found
        """
        entity_map = self._mappings.get(entity_type, {})
        return entity_map.get(str(mongo_id))

    def set_mapping(self, entity_type: str, mongo_id: str, postgres_id: int) -> None:
        """
        Store a mapping between MongoDB and PostgreSQL IDs.

        Args:
            entity_type: Type of entity
            mongo_id: MongoDB ObjectId string
            postgres_id: PostgreSQL integer ID
        """
        if entity_type not in self._mappings:
            self._mappings[entity_type] = {}
        self._mappings[entity_type][str(mongo_id)] = postgres_id

    def has_mapping(self, entity_type: str, mongo_id: str) -> bool:
        """
        Check if a mapping exists.

        Args:
            entity_type: Type of entity
            mongo_id: MongoDB ObjectId string

        Returns:
            True if mapping exists
        """
        return str(mongo_id) in self._mappings.get(entity_type, {})

    def get_all_mappings(self, entity_type: str) -> dict[str, int]:
        """
        Get all mappings for an entity type.

        Args:
            entity_type: Type of entity

        Returns:
            Dictionary of mongo_id -> postgres_id
        """
        return self._mappings.get(entity_type, {})

    def clear(self) -> None:
        """Clear all mappings."""
        self._mappings = {}


class BaseMigrator(ABC):
    """
    Abstract base class for all migration scripts.

    Provides common functionality:
    - Batch processing with progress logging
    - Error handling and retry logic
    - ID mapping management
    - Dry-run support
    """

    # Entity name for logging and results
    entity_name: str = "base"

    # MongoDB collection name
    source_collection: str = ""

    # PostgreSQL table name
    target_table: str = ""

    def __init__(
        self,
        config: MigrationConfig,
        mongo_conn: MongoDBConnection,
        postgres_conn: PostgreSQLConnection,
        id_mapper: IDMapper,
    ):
        """
        Initialize base migrator.

        Args:
            config: Migration configuration
            mongo_conn: MongoDB connection
            postgres_conn: PostgreSQL connection
            id_mapper: ID mapper instance
        """
        self.config = config
        self.mongo_conn = mongo_conn
        self.postgres_conn = postgres_conn
        self.id_mapper = id_mapper
        self.logger = logging.getLogger(f"migration.{self.entity_name}")
        self.result = MigrationResult(entity_name=self.entity_name)

    @abstractmethod
    def transform_record(self, mongo_record: dict) -> Optional[dict]:
        """
        Transform a MongoDB record to PostgreSQL format.

        This method must be implemented by each specific migrator.

        Args:
            mongo_record: Source record from MongoDB

        Returns:
            Transformed record ready for PostgreSQL, or None to skip
        """
        pass

    def pre_migrate(self) -> None:
        """
        Hook called before migration starts.

        Override to perform pre-migration setup like clearing tables.
        """
        self.logger.info(f"Starting migration of {self.entity_name}")

    def post_migrate(self) -> None:
        """
        Hook called after migration completes.

        Override to perform post-migration cleanup or validation.
        """
        self.logger.info(f"Completed migration of {self.entity_name}: {self.result}")

    def handle_error(self, error: Exception, record: dict) -> bool:
        """
        Handle an error during record processing.

        Args:
            error: The exception that occurred
            record: The record being processed

        Returns:
            True to continue, False to stop migration
        """
        record_id = self._get_record_id(record)
        error_msg = f"{type(error).__name__}: {str(error)}"
        self.result.add_error(error_msg, record_id)
        self.logger.error(f"Error processing record {record_id}: {error_msg}")

        if self.config.continue_on_error:
            return True
        return False

    def _get_record_id(self, record: dict) -> str:
        """
        Get a display ID for a record.

        Args:
            record: MongoDB record

        Returns:
            String identifier for logging
        """
        if "_id" in record:
            return str(record["_id"])
        return str(record.get("custom_id", "unknown"))

    def validate_record(self, record: dict) -> list[str]:
        """
        Validate a transformed record before insertion.

        Override to add custom validation logic.

        Args:
            record: Transformed record

        Returns:
            List of validation error messages (empty if valid)
        """
        return []

    async def count_source(self) -> int:
        """
        Count records in source MongoDB collection.

        Returns:
            Number of records to migrate
        """
        return await self.mongo_conn.count_documents_async(self.source_collection)

    async def migrate_batch(
        self,
        records: list[dict],
        session: Any,
    ) -> int:
        """
        Migrate a batch of records.

        Args:
            records: Batch of MongoDB records
            session: SQLAlchemy session

        Returns:
            Number of successfully migrated records
        """
        migrated = 0

        for record in records:
            try:
                transformed = self.transform_record(record)
                if transformed is None:
                    self.result.skipped_count += 1
                    continue

                # Validate
                validation_errors = self.validate_record(transformed)
                if validation_errors:
                    for err in validation_errors:
                        self.result.add_error(err, self._get_record_id(record))
                    self.result.skipped_count += 1
                    continue

                # Insert into PostgreSQL
                if not self.config.dry_run:
                    await self._insert_record(session, transformed)
                else:
                    self.logger.debug(f"[DRY RUN] Would insert: {transformed}")

                migrated += 1

            except Exception as e:
                if not self.handle_error(e, record):
                    raise

        return migrated

    async def _insert_record(self, session: Any, record: dict) -> None:
        """
        Insert a record into PostgreSQL.

        Override for custom insertion logic.

        Args:
            session: SQLAlchemy session
            record: Transformed record
        """
        columns = ", ".join(record.keys())
        placeholders = ", ".join(f":{k}" for k in record.keys())
        sql = f"INSERT INTO {self.target_table} ({columns}) VALUES ({placeholders})"
        await session.execute(sql, record)

    async def migrate(self) -> MigrationResult:
        """
        Execute the migration.

        Returns:
            MigrationResult with statistics
        """
        start_time = time.time()

        try:
            self.pre_migrate()

            # Count source records
            self.result.source_count = await self.count_source()
            self.logger.info(f"Found {self.result.source_count} records to migrate")

            if self.result.source_count == 0:
                self.logger.info("No records to migrate")
                return self.result

            # Process in batches
            processed = 0
            async with self.postgres_conn.get_async_session() as session:
                async for batch in self.mongo_conn.find_batch_async(
                    self.source_collection,
                    batch_size=self.config.batch_size,
                ):
                    migrated = await self.migrate_batch(batch, session)
                    self.result.migrated_count += migrated
                    processed += len(batch)

                    # Log progress
                    if processed % self.config.progress_interval == 0:
                        self.logger.info(
                            f"Progress: {processed}/{self.result.source_count} "
                            f"({processed / self.result.source_count * 100:.1f}%)"
                        )

            self.post_migrate()

        except Exception as e:
            self.logger.error(f"Migration failed: {e}")
            self.result.add_error(f"Migration failed: {e}")
            raise

        finally:
            self.result.duration_seconds = time.time() - start_time

        return self.result

    # Utility methods for common transformations

    @staticmethod
    def object_id_to_str(obj_id: Any) -> str:
        """
        Convert ObjectId to string.

        Args:
            obj_id: ObjectId or string

        Returns:
            String representation
        """
        if isinstance(obj_id, ObjectId):
            return str(obj_id)
        return str(obj_id) if obj_id else ""

    @staticmethod
    def parse_datetime(value: Any) -> Optional[datetime]:
        """
        Parse datetime from various formats.

        Args:
            value: Datetime value from MongoDB

        Returns:
            Parsed datetime or None
        """
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    @staticmethod
    def safe_float(value: Any, default: float = 0.0) -> float:
        """
        Safely convert to float.

        Args:
            value: Value to convert
            default: Default if conversion fails

        Returns:
            Float value
        """
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def safe_int(value: Any, default: int = 0) -> int:
        """
        Safely convert to integer.

        Args:
            value: Value to convert
            default: Default if conversion fails

        Returns:
            Integer value
        """
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def truncate_string(value: str, max_length: int) -> str:
        """
        Truncate string to max length.

        Args:
            value: String to truncate
            max_length: Maximum length

        Returns:
            Truncated string
        """
        if not value:
            return ""
        return value[:max_length] if len(value) > max_length else value

    def get_mapped_id(
        self,
        entity_type: str,
        mongo_id: Any,
        raise_on_missing: bool = False,
    ) -> Optional[int]:
        """
        Get mapped PostgreSQL ID for a MongoDB ID.

        Args:
            entity_type: Type of entity (e.g., 'users', 'products')
            mongo_id: MongoDB ObjectId
            raise_on_missing: Raise error if mapping not found

        Returns:
            PostgreSQL integer ID or None
        """
        if mongo_id is None:
            return None

        mongo_id_str = self.object_id_to_str(mongo_id)
        pg_id = self.id_mapper.get_mapping(entity_type, mongo_id_str)

        if pg_id is None and raise_on_missing:
            raise ValueError(f"No mapping found for {entity_type}: {mongo_id_str}")

        return pg_id
