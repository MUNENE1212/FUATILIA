"""
Migration Orchestrator

Runs all migrations in the correct order with progress tracking
and error recovery.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import IDMapper, MigrationResult
from .validate import MigrationValidator

# Import all migrators
from .migrate_tenants import TenantMigrator
from .migrate_organizations import OrganizationMigrator
from .migrate_users import UserMigrator
from .migrate_categories import CategoryMigrator
from .migrate_products import ProductMigrator
from .migrate_customers import CustomerMigrator
from .migrate_cash_accounts import CashAccountMigrator
from .migrate_sales import SaleMigrator
from .migrate_transactions import CashTransactionMigrator
from .migrate_expenses import ExpenseMigrator


class MigrationOrchestrator:
    """
    Orchestrates the complete migration process.

    Runs migrations in the correct order:
    1. Phase 3A - Reference Data:
       - Tenants
       - Organizations
       - Users
       - Categories
       - Products
       - Customers

    2. Phase 3B - Transactional Data:
       - Cash Accounts
       - Sales
       - Expenses
       - Cash Transactions
    """

    def __init__(self, config: MigrationConfig):
        """
        Initialize the orchestrator.

        Args:
            config: Migration configuration
        """
        self.config = config
        self.logger = config.setup_logging()
        self.results: list[MigrationResult] = []
        self.id_mapper = IDMapper(config.id_mapping_file)

        # Connections
        self.mongo_conn = MongoDBConnection(config)
        self.postgres_conn = PostgreSQLConnection(config)

        # Cached IDs
        self._tenant_id: Optional[int] = None
        self._organization_id: Optional[int] = None

    async def run_all(self, skip_validation: bool = False) -> dict:
        """
        Run all migrations in order.

        Args:
            skip_validation: Skip post-migration validation

        Returns:
            Dictionary with all migration results
        """
        start_time = datetime.utcnow()
        self.logger.info("=" * 60)
        self.logger.info("STARTING MIGRATION")
        self.logger.info(f"Dry Run: {self.config.dry_run}")
        self.logger.info(f"Batch Size: {self.config.batch_size}")
        self.logger.info("=" * 60)

        # Load existing ID mappings
        self.id_mapper.load()

        try:
            # Connect to databases
            await self._connect()

            # Phase 3A: Reference Data
            self.logger.info("\n" + "=" * 60)
            self.logger.info("PHASE 3A: Reference Data Migration")
            self.logger.info("=" * 60)

            await self._migrate_tenants()
            await self._migrate_organizations()
            await self._migrate_users()
            await self._migrate_categories()
            await self._migrate_products()
            await self._migrate_customers()

            # Phase 3B: Transactional Data
            self.logger.info("\n" + "=" * 60)
            self.logger.info("PHASE 3B: Transactional Data Migration")
            self.logger.info("=" * 60)

            await self._migrate_cash_accounts()
            await self._migrate_sales()
            await self._migrate_expenses()
            await self._migrate_cash_transactions()

            # Save ID mappings
            self.id_mapper.save()

            # Validation
            if not skip_validation and not self.config.dry_run:
                self.logger.info("\n" + "=" * 60)
                self.logger.info("VALIDATION")
                self.logger.info("=" * 60)
                await self._validate()

        except Exception as e:
            self.logger.error(f"Migration failed: {e}")
            raise

        finally:
            await self._disconnect()

        # Compile summary
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        summary = {
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "dry_run": self.config.dry_run,
            "total_migrated": sum(r.migrated_count for r in self.results),
            "total_errors": sum(r.error_count for r in self.results),
            "results": [r.to_dict() for r in self.results],
        }

        self._print_summary(summary)

        return summary

    async def _connect(self) -> None:
        """Connect to databases."""
        self.logger.info("Connecting to databases...")
        await self.mongo_conn.connect_async()
        await self.postgres_conn.connect_async()
        self.logger.info("Database connections established")

    async def _disconnect(self) -> None:
        """Disconnect from databases."""
        self.logger.info("Disconnecting from databases...")
        await self.mongo_conn.disconnect_async()
        await self.postgres_conn.disconnect_async()
        self.logger.info("Database connections closed")

    async def _migrate_tenants(self) -> None:
        """Migrate tenants."""
        migrator = TenantMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper
        )
        result = await migrator.migrate()
        self.results.append(result)
        self._tenant_id = migrator.tenant_id

    async def _migrate_organizations(self) -> None:
        """Migrate organizations."""
        migrator = OrganizationMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)
        self._organization_id = migrator.organization_id

    async def _migrate_users(self) -> None:
        """Migrate users."""
        migrator = UserMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_categories(self) -> None:
        """Migrate categories."""
        migrator = CategoryMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_products(self) -> None:
        """Migrate products."""
        migrator = ProductMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_customers(self) -> None:
        """Migrate customers."""
        migrator = CustomerMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_cash_accounts(self) -> None:
        """Migrate cash accounts."""
        migrator = CashAccountMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_sales(self) -> None:
        """Migrate sales."""
        migrator = SaleMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
            organization_id=self._organization_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_expenses(self) -> None:
        """Migrate expenses."""
        migrator = ExpenseMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
            organization_id=self._organization_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _migrate_cash_transactions(self) -> None:
        """Migrate cash transactions."""
        migrator = CashTransactionMigrator(
            self.config, self.mongo_conn, self.postgres_conn, self.id_mapper,
            tenant_id=self._tenant_id,
            organization_id=self._organization_id,
        )
        result = await migrator.migrate()
        self.results.append(result)

    async def _validate(self) -> None:
        """Run post-migration validation."""
        validator = MigrationValidator(
            self.config, self.mongo_conn, self.postgres_conn
        )
        summary = await validator.validate_all()

        # Print validation report
        print("\n" + validator.generate_report())

        # Save validation report
        report_path = Path(self.config.id_mapping_file).parent / "validation_report.json"
        with open(report_path, "w") as f:
            json.dump(summary, f, indent=2, default=str)
        self.logger.info(f"Validation report saved to: {report_path}")

    def _print_summary(self, summary: dict) -> None:
        """Print migration summary."""
        print("\n" + "=" * 60)
        print("MIGRATION SUMMARY")
        print("=" * 60)
        print(f"Start Time: {summary['start_time']}")
        print(f"End Time: {summary['end_time']}")
        print(f"Duration: {summary['duration_seconds']:.2f} seconds")
        print(f"Dry Run: {summary['dry_run']}")
        print(f"Total Records Migrated: {summary['total_migrated']}")
        print(f"Total Errors: {summary['total_errors']}")
        print("\nPer-Entity Results:")
        print("-" * 40)

        for result in summary["results"]:
            status = "OK" if result.get("error_count", 0) == 0 else "ERROR"
            print(f"  [{status}] {result['entity']}: {result['migrated_count']}/{result['source_count']}")

        print("=" * 60)


async def run_migration(
    dry_run: bool = True,
    config_override: Optional[dict] = None,
) -> dict:
    """
    Convenience function to run the complete migration.

    Args:
        dry_run: Run in dry-run mode (no actual changes)
        config_override: Optional configuration overrides

    Returns:
        Migration summary dictionary

    Example:
        # Dry run
        result = await run_migration(dry_run=True)

        # Live migration
        result = await run_migration(dry_run=False)
    """
    config = MigrationConfig()

    if config_override:
        for key, value in config_override.items():
            if hasattr(config, key):
                setattr(config, key, value)

    config.dry_run = dry_run

    orchestrator = MigrationOrchestrator(config)
    return await orchestrator.run_all()


def main():
    """
    Main entry point for command-line execution.

    Usage:
        python -m migrations.mongodb_to_postgres.run_all [--live] [--batch-size N]
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Migrate data from MongoDB to PostgreSQL"
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run actual migration (default is dry-run)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Number of records per batch (default: 1000)",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip post-migration validation",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="Path to log file",
    )

    args = parser.parse_args()

    # Create config with overrides
    config = MigrationConfig(
        dry_run=not args.live,
        batch_size=args.batch_size,
        log_level=args.log_level,
        log_file=args.log_file,
    )

    # Run migration
    orchestrator = MigrationOrchestrator(config)

    try:
        result = asyncio.run(orchestrator.run_all(skip_validation=args.skip_validation))
        sys.exit(0 if result["total_errors"] == 0 else 1)
    except KeyboardInterrupt:
        print("\nMigration interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nMigration failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
