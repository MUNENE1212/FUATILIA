"""
Database configuration with Row-Level Security (RLS)
Multi-tenant PostgreSQL with proper tenant isolation
"""
from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_pre_ping=True,  # Verify connections before using
    echo=settings.DEBUG,  # Log SQL in development
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base class for all models"""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session with RLS support

    Usage:
        @app.get("/sales")
        async def get_sales(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def set_tenant_context(session: AsyncSession, tenant_id: int) -> None:
    """
    Set PostgreSQL session variable for Row-Level Security

    This is critical for multi-tenant isolation. All queries will
    automatically filter by tenant_id at the database level.

    Args:
        session: Database session
        tenant_id: Tenant ID to set as context
    """
    # Use parameterized query to prevent SQL injection
    await session.execute(
        text("SET LOCAL app.current_tenant_id = :tenant_id"),
        {"tenant_id": tenant_id}
    )
    logger.debug("tenant_context_set", tenant_id=tenant_id)


async def init_db() -> None:
    """
    Initialize database with RLS policies

    This should be called on application startup
    """
    logger.info("initializing_database")

    # Import all models here to ensure they're registered
    from app.modules.tenant.models import Tenant  # noqa
    from app.modules.auth.models import User  # noqa
    from app.modules.inventory.models import Product  # noqa
    from app.modules.sales.models import Sale  # noqa
    from app.modules.financial.models import Expense  # noqa

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Enable Row-Level Security on all tables
    await enable_rls()

    logger.info("database_initialized")


async def enable_rls() -> None:
    """
    Enable Row-Level Security on all multi-tenant tables

    This creates database-level policies that automatically filter
    queries by tenant_id, preventing data leakage between tenants.
    """
    logger.info("enabling_row_level_security")

    # List of tables that need RLS (must have tenant_id column)
    multi_tenant_tables = [
        "users",
        "products",
        "sales",
        "expenses",
        "cash_accounts",
        "suppliers",
        "customers",
        "cash_reconciliations",
        "categories",
        "shift_handovers",
        "organizations",
        "financial_audit_logs",
        "bi_queries",
        "bibot_conversations",
        "bibot_messages",
        "bibot_knowledge",
    ]

    async with AsyncSessionLocal() as session:
        for table_name in multi_tenant_tables:
            try:
                # Enable RLS
                await session.execute(text(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY"))

                # Drop existing policies if they exist
                await session.execute(
                    text(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table_name}")
                )
                await session.execute(
                    text(f"DROP POLICY IF EXISTS tenant_insert_policy ON {table_name}")
                )

                # Create tenant isolation policy
                # This policy ensures users can only see rows from their tenant
                await session.execute(text(f"""
                    CREATE POLICY tenant_isolation_policy ON {table_name}
                    USING (
                        tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::bigint
                    )
                """))

                # Policy for inserts (ensure tenant_id is set correctly)
                await session.execute(text(f"""
                    CREATE POLICY tenant_insert_policy ON {table_name}
                    WITH CHECK (
                        tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::bigint
                    )
                """))

                # Commit after each successful table
                await session.commit()
                logger.debug("rls_policy_created", table=table_name)

            except Exception as e:
                # Rollback on error so we can continue with next table
                await session.rollback()
                logger.error("rls_policy_failed", table=table_name, error=str(e))

    logger.info("row_level_security_enabled")


async def disable_rls() -> None:
    """
    Disable Row-Level Security (for migrations or admin tasks)

    WARNING: Only use this for maintenance operations!
    """
    logger.warning("disabling_row_level_security")

    multi_tenant_tables = [
        "users",
        "products",
        "sales",
        "expenses",
        "cash_accounts",
        "suppliers",
        "customers",
        "cash_reconciliations",
        "categories",
        "shift_handovers",
        "organizations",
        "financial_audit_logs",
        "bi_queries",
        "bibot_conversations",
        "bibot_messages",
        "bibot_knowledge",
    ]

    async with AsyncSessionLocal() as session:
        for table_name in multi_tenant_tables:
            try:
                await session.execute(text(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY"))
            except Exception as e:
                logger.error("rls_disable_failed", table=table_name, error=str(e))

        await session.commit()


# PgBouncer configuration
def get_pgbouncer_url() -> str:
    """
    Get PgBouncer connection URL

    PgBouncer provides connection pooling which is critical for
    multi-tenant performance at scale.

    Example:
        DATABASE_URL=postgresql://user:pass@pgbouncer:6432/dbname
    """
    if settings.PGBOUNCER_HOST:
        return (
            f"postgresql+asyncpg://{settings.PGBOUNCER_USER}:"
            f"{settings.PGBOUNCER_PASSWORD}@"
            f"{settings.PGBOUNCER_HOST}:{settings.PGBOUNCER_PORT}/"
            f"{settings.DATABASE_URL.split('/')[-1]}"
        )
    return settings.DATABASE_URL


async def check_database_connection() -> bool:
    """
    Check if database connection is healthy

    Returns:
        True if connection is healthy, False otherwise
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            return True
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        return False


async def get_database_stats() -> dict:
    """
    Get database statistics for monitoring

    Returns:
        Dictionary with database stats
    """
    async with AsyncSessionLocal() as session:
        # Get connection pool stats
        pool = engine.pool
        return {
            "pool_size": pool.size(),
            "checked_in_connections": pool.checkedin(),
            "checked_out_connections": pool.checkedout(),
            "overflow": pool.overflow(),
            "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        }
