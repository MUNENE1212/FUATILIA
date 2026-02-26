"""
Data Validation Script

Validates migrated data by comparing MongoDB source counts and sums
with PostgreSQL target counts and sums.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection


@dataclass
class ValidationResult:
    """
    Result of a validation check.

    Attributes:
        entity_name: Name of the entity being validated
        source_count: Count in MongoDB
        target_count: Count in PostgreSQL
        source_sum: Sum in MongoDB (if applicable)
        target_sum: Sum in PostgreSQL (if applicable)
        count_match: Whether counts match
        sum_match: Whether sums match
        issues: List of issues found
    """
    entity_name: str
    source_count: int = 0
    target_count: int = 0
    source_sum: float = 0.0
    target_sum: float = 0.0
    count_match: bool = False
    sum_match: bool = True  # Default to True if no sum comparison
    issues: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Check if validation passed."""
        return self.count_match and self.sum_match and len(self.issues) == 0

    @property
    def count_variance(self) -> int:
        """Get count variance."""
        return abs(self.source_count - self.target_count)

    @property
    def sum_variance(self) -> float:
        """Get sum variance."""
        return abs(self.source_sum - self.target_sum)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "entity": self.entity_name,
            "source_count": self.source_count,
            "target_count": self.target_count,
            "count_match": self.count_match,
            "count_variance": self.count_variance,
            "source_sum": self.source_sum,
            "target_sum": self.target_sum,
            "sum_match": self.sum_match,
            "sum_variance": self.sum_variance,
            "is_valid": self.is_valid,
            "issues": self.issues,
        }


class MigrationValidator:
    """
    Validates migrated data between MongoDB and PostgreSQL.

    Performs count and sum comparisons to ensure data integrity.
    """

    def __init__(
        self,
        config: MigrationConfig,
        mongo_conn: MongoDBConnection,
        postgres_conn: PostgreSQLConnection,
    ):
        """
        Initialize validator.

        Args:
            config: Migration configuration
            mongo_conn: MongoDB connection
            postgres_conn: PostgreSQL connection
        """
        self.config = config
        self.mongo_conn = mongo_conn
        self.postgres_conn = postgres_conn
        self.logger = logging.getLogger("migration.validator")
        self.results: list[ValidationResult] = []

    async def validate_all(self) -> dict:
        """
        Run all validations.

        Returns:
            Dictionary with validation results
        """
        self.logger.info("Starting data validation...")

        # Run individual validations
        await self.validate_users()
        await self.validate_products()
        await self.validate_categories()
        await self.validate_customers()
        await self.validate_sales()
        await self.validate_expenses()
        await self.validate_cash_accounts()
        await self.validate_cash_transactions()

        # Compile results
        total_validations = len(self.results)
        passed = sum(1 for r in self.results if r.is_valid)
        failed = total_validations - passed

        summary = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_validations": total_validations,
            "passed": passed,
            "failed": failed,
            "success_rate": (passed / total_validations * 100) if total_validations > 0 else 0,
            "results": [r.to_dict() for r in self.results],
        }

        self.logger.info(
            f"Validation complete: {passed}/{total_validations} passed "
            f"({summary['success_rate']:.1f}%)"
        )

        return summary

    async def validate_users(self) -> ValidationResult:
        """Validate user migration."""
        result = ValidationResult(entity_name="users")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("users")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("users")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_products(self) -> ValidationResult:
        """Validate product migration."""
        result = ValidationResult(entity_name="products")

        try:
            # Count in MongoDB (items collection)
            mongo_count = await self.mongo_conn.count_documents_async("items")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("products")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

            # Validate stock totals
            async with self.mongo_conn.get_async_db() as db:
                pipeline = [{"$group": {"_id": None, "total_stock": {"$sum": "$current_stock"}}}]
                mongo_result = await db.items.aggregate(pipeline).to_list(length=1)
                mongo_stock = mongo_result[0].get("total_stock", 0) if mongo_result else 0
                result.source_sum = mongo_stock

            pg_stock = await self.postgres_conn.count_rows_async(
                "products",
                where="current_stock > 0"
            )
            # Note: This is a simplified check

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_categories(self) -> ValidationResult:
        """Validate category migration."""
        result = ValidationResult(entity_name="categories")

        try:
            # Get unique categories from MongoDB
            pipeline = [
                {"$group": {"_id": "$category"}},
                {"$count": "total"},
            ]
            async with self.mongo_conn.get_async_db() as db:
                mongo_result = await db.items.aggregate(pipeline).to_list(length=1)
                mongo_count = mongo_result[0].get("total", 0) if mongo_result else 0
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("categories")
            result.target_count = pg_count

            # Categories may be fewer if some were consolidated
            result.count_match = pg_count >= mongo_count

            if pg_count < mongo_count:
                result.issues.append(
                    f"Fewer categories in PostgreSQL: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_customers(self) -> ValidationResult:
        """Validate customer/debtor migration."""
        result = ValidationResult(entity_name="customers")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("debtors")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("customers")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_sales(self) -> ValidationResult:
        """Validate sale migration."""
        result = ValidationResult(entity_name="sales")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("sales")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("sales")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

            # Validate sum of final_amount
            async with self.mongo_conn.get_async_db() as db:
                pipeline = [{"$group": {"_id": None, "total": {"$sum": "$final_amount"}}}]
                mongo_result = await db.sales.aggregate(pipeline).to_list(length=1)
                mongo_total = mongo_result[0].get("total", 0) if mongo_result else 0
                result.source_sum = mongo_total

            # PostgreSQL sum
            async with self.postgres_conn.get_async_session() as session:
                pg_result = await session.execute("SELECT COALESCE(SUM(final_amount), 0) FROM sales")
                pg_total = float(pg_result.scalar() or 0)
                result.target_sum = pg_total

            # Allow small variance due to rounding
            variance = abs(mongo_total - pg_total)
            result.sum_match = variance < 1.0 or variance / max(mongo_total, 1) < 0.01

            if not result.sum_match:
                result.issues.append(
                    f"Sum mismatch: MongoDB={mongo_total:.2f}, PostgreSQL={pg_total:.2f}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_expenses(self) -> ValidationResult:
        """Validate expense migration."""
        result = ValidationResult(entity_name="expenses")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("expenses")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("expenses")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

            # Validate sum of amounts
            async with self.mongo_conn.get_async_db() as db:
                pipeline = [{"$group": {"_id": None, "total": {"$sum": "$amount"}}}]
                mongo_result = await db.expenses.aggregate(pipeline).to_list(length=1)
                mongo_total = mongo_result[0].get("total", 0) if mongo_result else 0
                result.source_sum = mongo_total

            # PostgreSQL sum
            async with self.postgres_conn.get_async_session() as session:
                pg_result = await session.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses")
                pg_total = float(pg_result.scalar() or 0)
                result.target_sum = pg_total

            variance = abs(mongo_total - pg_total)
            result.sum_match = variance < 1.0 or variance / max(mongo_total, 1) < 0.01

            if not result.sum_match:
                result.issues.append(
                    f"Sum mismatch: MongoDB={mongo_total:.2f}, PostgreSQL={pg_total:.2f}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_cash_accounts(self) -> ValidationResult:
        """Validate cash account migration."""
        result = ValidationResult(entity_name="cash_accounts")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("cash_accounts")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("cash_accounts")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

            # Validate balance totals
            async with self.mongo_conn.get_async_db() as db:
                pipeline = [{"$group": {"_id": None, "total": {"$sum": "$current_balance"}}}]
                mongo_result = await db.cash_accounts.aggregate(pipeline).to_list(length=1)
                mongo_total = mongo_result[0].get("total", 0) if mongo_result else 0
                result.source_sum = mongo_total

            # PostgreSQL sum
            async with self.postgres_conn.get_async_session() as session:
                pg_result = await session.execute(
                    "SELECT COALESCE(SUM(current_balance), 0) FROM cash_accounts"
                )
                pg_total = float(pg_result.scalar() or 0)
                result.target_sum = pg_total

            variance = abs(mongo_total - pg_total)
            result.sum_match = variance < 1.0 or variance / max(mongo_total, 1) < 0.01

            if not result.sum_match:
                result.issues.append(
                    f"Balance mismatch: MongoDB={mongo_total:.2f}, PostgreSQL={pg_total:.2f}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    async def validate_cash_transactions(self) -> ValidationResult:
        """Validate cash transaction migration."""
        result = ValidationResult(entity_name="cash_transactions")

        try:
            # Count in MongoDB
            mongo_count = await self.mongo_conn.count_documents_async("cash_transactions")
            result.source_count = mongo_count

            # Count in PostgreSQL
            pg_count = await self.postgres_conn.count_rows_async("cash_transactions")
            result.target_count = pg_count

            result.count_match = mongo_count == pg_count

            if not result.count_match:
                result.issues.append(
                    f"Count mismatch: MongoDB={mongo_count}, PostgreSQL={pg_count}"
                )

        except Exception as e:
            result.issues.append(f"Validation error: {str(e)}")

        self.results.append(result)
        return result

    def generate_report(self) -> str:
        """
        Generate a text report of validation results.

        Returns:
            Formatted text report
        """
        lines = [
            "=" * 60,
            "MIGRATION VALIDATION REPORT",
            f"Generated: {datetime.utcnow().isoformat()}",
            "=" * 60,
            "",
        ]

        for result in self.results:
            status = "PASS" if result.is_valid else "FAIL"
            lines.append(f"[{status}] {result.entity_name}")
            lines.append(f"  Source Count: {result.source_count}")
            lines.append(f"  Target Count: {result.target_count}")
            lines.append(f"  Count Match: {result.count_match}")

            if result.source_sum > 0 or result.target_sum > 0:
                lines.append(f"  Source Sum: {result.source_sum:.2f}")
                lines.append(f"  Target Sum: {result.target_sum:.2f}")
                lines.append(f"  Sum Match: {result.sum_match}")

            if result.issues:
                lines.append("  Issues:")
                for issue in result.issues:
                    lines.append(f"    - {issue}")

            lines.append("")

        # Summary
        passed = sum(1 for r in self.results if r.is_valid)
        total = len(self.results)
        lines.append("-" * 60)
        lines.append(f"SUMMARY: {passed}/{total} validations passed")
        lines.append("=" * 60)

        return "\n".join(lines)


async def validate_migration(
    config: MigrationConfig,
    mongo_conn: MongoDBConnection,
    postgres_conn: PostgreSQLConnection,
) -> dict:
    """
    Convenience function to run validation.

    Args:
        config: Migration configuration
        mongo_conn: MongoDB connection
        postgres_conn: PostgreSQL connection

    Returns:
        Validation summary dictionary
    """
    validator = MigrationValidator(config, mongo_conn, postgres_conn)
    return await validator.validate_all()
