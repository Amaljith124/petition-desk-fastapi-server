"""Async engine for the read-only vector search. No schema changes here: tables belong to the Node server's DB scripts."""

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_pre_ping=True,
    pool_recycle=settings.DB_POOL_RECYCLE,
)
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)


async def init_db() -> None:
    """Confirms the database is reachable and the vector extension exists."""
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
        result = await conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
        if result.first() is None:
            logger.warning("init_db: the vector extension is missing; run the Node server's updatedb first")
        else:
            logger.info("init_db: vector extension present")


async def close_db() -> None:
    await engine.dispose()
