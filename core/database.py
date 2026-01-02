"""Database management."""

import logging
from pathlib import Path

from sqlalchemy import Column, DateTime, String, Text, create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

logger = logging.getLogger(__name__)

Base = declarative_base()


class PluginInstance(Base):
    """Plugin instance configuration."""

    __tablename__ = "plugin_instances"

    instance_id = Column(String(36), primary_key=True)  # UUID
    plugin_id = Column(String(100), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    config_json = Column(Text, nullable=False)  # Non-sensitive config as JSON
    enabled = Column(String(10), nullable=False, default="true")  # 'true' or 'false'
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


class Database:
    """Database connection manager."""

    def __init__(self, db_path: Path) -> None:
        """Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}",
            echo=False,
        )
        self.SessionLocal = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def init_db(self) -> None:
        """Initialize database schema."""
        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create tables
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info(
            "Database initialized",
            extra={"db_path": str(self.db_path)},
        )

    async def close(self) -> None:
        """Close database connections."""
        await self.engine.dispose()
        logger.info("Database connections closed")

    async def get_session(self) -> AsyncSession:
        """Get database session.
        
        Returns:
            Async database session
        """
        async with self.SessionLocal() as session:
            return session
