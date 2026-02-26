"""
Migration Configuration

Centralized configuration for MongoDB to PostgreSQL migration.
All settings can be overridden via environment variables.
"""

import os
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import logging


class MigrationMode(str, Enum):
    """Migration execution modes"""
    DRY_RUN = "dry_run"  # Simulate migration without writing
    LIVE = "live"       # Execute actual migration
    VALIDATE_ONLY = "validate_only"  # Only run validation


@dataclass
class MigrationConfig:
    """
    Configuration for MongoDB to PostgreSQL migration.

    All settings can be overridden via environment variables.
    Environment variable names match the field names in uppercase.

    Attributes:
        mongodb_url: MongoDB connection string
        mongodb_db_name: MongoDB database name
        postgres_url: PostgreSQL connection string
        batch_size: Number of records to process per batch
        dry_run: If True, simulate without writing to PostgreSQL
        continue_on_error: If True, continue migration on non-fatal errors
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for logging output
        progress_interval: How often to log progress (in records)
        max_retries: Maximum retries for failed operations
        retry_delay_seconds: Delay between retries
        default_tenant_slug: Slug for the default tenant to create
        default_org_code: Code for the default organization
    """

    # MongoDB Connection Settings
    mongodb_url: str = field(default_factory=lambda: os.getenv("MONGODB_URL", "mongodb://localhost:27017"))
    mongodb_db_name: str = field(default_factory=lambda: os.getenv("MONGODB_DB_NAME", "smartbiz"))

    # PostgreSQL Connection Settings
    postgres_host: str = field(default_factory=lambda: os.getenv("POSTGRES_HOST", "localhost"))
    postgres_port: int = field(default_factory=lambda: int(os.getenv("POSTGRES_PORT", "5432")))
    postgres_db: str = field(default_factory=lambda: os.getenv("POSTGRES_DB", "smartbiz"))
    postgres_user: str = field(default_factory=lambda: os.getenv("POSTGRES_USER", "postgres"))
    postgres_password: str = field(default_factory=lambda: os.getenv("POSTGRES_PASSWORD", ""))

    # Migration Settings
    batch_size: int = field(default_factory=lambda: int(os.getenv("MIGRATION_BATCH_SIZE", "1000")))
    dry_run: bool = field(default_factory=lambda: os.getenv("MIGRATION_DRY_RUN", "true").lower() == "true")
    continue_on_error: bool = field(default_factory=lambda: os.getenv("MIGRATION_CONTINUE_ON_ERROR", "true").lower() == "true")

    # Logging Settings
    log_level: str = field(default_factory=lambda: os.getenv("MIGRATION_LOG_LEVEL", "INFO"))
    log_file: Optional[str] = field(default_factory=lambda: os.getenv("MIGRATION_LOG_FILE", None))
    progress_interval: int = field(default_factory=lambda: int(os.getenv("MIGRATION_PROGRESS_INTERVAL", "100")))

    # Retry Settings
    max_retries: int = field(default_factory=lambda: int(os.getenv("MIGRATION_MAX_RETRIES", "3")))
    retry_delay_seconds: float = field(default_factory=lambda: float(os.getenv("MIGRATION_RETRY_DELAY", "1.0")))

    # Default Entity Settings (for single-tenant v1 data)
    default_tenant_slug: str = field(default_factory=lambda: os.getenv("DEFAULT_TENANT_SLUG", "migrated-tenant"))
    default_tenant_name: str = field(default_factory=lambda: os.getenv("DEFAULT_TENANT_NAME", "Migrated Business"))
    default_org_code: str = field(default_factory=lambda: os.getenv("DEFAULT_ORG_CODE", "MAIN"))
    default_org_name: str = field(default_factory=lambda: os.getenv("DEFAULT_ORG_NAME", "Main Branch"))

    # ID Mapping Storage
    id_mapping_file: str = field(default_factory=lambda: os.getenv("MIGRATION_ID_MAPPING_FILE", "migration_id_mapping.json"))

    @property
    def postgres_url(self) -> str:
        """
        Build PostgreSQL connection URL from components.

        Returns:
            PostgreSQL connection string
        """
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def async_postgres_url(self) -> str:
        """
        Build async PostgreSQL connection URL from components.

        Returns:
            Async PostgreSQL connection string
        """
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    def setup_logging(self) -> logging.Logger:
        """
        Configure and return a logger for migration operations.

        Returns:
            Configured logger instance
        """
        logger = logging.getLogger("migration")
        logger.setLevel(getattr(logging, self.log_level.upper(), logging.INFO))

        # Clear existing handlers
        logger.handlers = []

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, self.log_level.upper(), logging.INFO))
        console_format = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_format)
        logger.addHandler(console_handler)

        # File handler (optional)
        if self.log_file:
            file_handler = logging.FileHandler(self.log_file)
            file_handler.setLevel(logging.DEBUG)
            file_format = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
            file_handler.setFormatter(file_format)
            logger.addHandler(file_handler)

        return logger

    def validate(self) -> list[str]:
        """
        Validate configuration settings.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        if not self.mongodb_url:
            errors.append("MongoDB URL is required")

        if not self.mongodb_db_name:
            errors.append("MongoDB database name is required")

        if not self.postgres_host:
            errors.append("PostgreSQL host is required")

        if not self.postgres_db:
            errors.append("PostgreSQL database name is required")

        if not self.postgres_user:
            errors.append("PostgreSQL user is required")

        if self.batch_size < 1:
            errors.append("Batch size must be at least 1")

        if self.batch_size > 10000:
            errors.append("Batch size should not exceed 10000 for memory efficiency")

        if self.max_retries < 0:
            errors.append("Max retries cannot be negative")

        if self.retry_delay_seconds < 0:
            errors.append("Retry delay cannot be negative")

        return errors

    def __str__(self) -> str:
        """
        Return string representation with sensitive data masked.

        Returns:
            Safe string representation of config
        """
        masked_mongo = self._mask_connection_string(self.mongodb_url)
        masked_postgres = self._mask_connection_string(self.postgres_url)

        return (
            f"MigrationConfig(\n"
            f"  mongodb_url='{masked_mongo}',\n"
            f"  mongodb_db_name='{self.mongodb_db_name}',\n"
            f"  postgres_url='{masked_postgres}',\n"
            f"  batch_size={self.batch_size},\n"
            f"  dry_run={self.dry_run},\n"
            f"  continue_on_error={self.continue_on_error},\n"
            f"  log_level='{self.log_level}',\n"
            f"  progress_interval={self.progress_interval},\n"
            f")"
        )

    @staticmethod
    def _mask_connection_string(url: str) -> str:
        """
        Mask sensitive parts of a connection string.

        Args:
            url: Connection string to mask

        Returns:
            Connection string with password masked
        """
        if "@" in url and "://" in url:
            protocol, rest = url.split("://", 1)
            if "@" in rest:
                credentials, host_part = rest.split("@", 1)
                if ":" in credentials:
                    user, _ = credentials.split(":", 1)
                    return f"{protocol}://{user}:***@{host_part}"
        return url


# Default configuration instance
default_config = MigrationConfig()
