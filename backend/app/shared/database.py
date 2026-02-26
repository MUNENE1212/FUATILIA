"""
Database Connection and Session Management
Handles async database connections with SQLAlchemy
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool
from typing import AsyncGenerator
import logging

from app.shared.config import settings

logger = logging.getLogger(__name__)


# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.database_echo,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_pre_ping=True,  # Verify connections before using
    pool_use_lifo=True,  # Use LIFO to reduce idle connections
)

# Create async session maker
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


class Base(DeclarativeBase):
    """Base class for all database models"""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function to get database session
    Usage in FastAPI endpoints:
        db: AsyncSession = Depends(get_db)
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


async def init_db():
    """
    Initialize database - create all tables
    Note: In production, use Alembic migrations instead
    """
    # This should only be used in development
    # In production, use: alembic upgrade head
    async with engine.begin() as conn:
        # Import all models here to ensure they're registered with Base
        # from app.modules.auth.models import User
        # from app.modules.tenant.models import Tenant
        # await conn.run_sync(Base.metadata.create_all)
        pass


async def close_db():
    """Close database connections"""
    await engine.dispose()
    logger.info("Database connections closed")
