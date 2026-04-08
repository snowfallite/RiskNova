from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from typing import AsyncGenerator

from src.core.config import settings


class Base(DeclarativeBase):
    pass


engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    # Force pyodbc to use SQL_WVARCHAR for Unicode columns — fixes Cyrillic on Linux
    use_setinputsizes=True,
)


@event.listens_for(engine.sync_engine, "connect")
def _set_pyodbc_unicode(dbapi_connection, connection_record):
    """
    Ensure pyodbc uses UTF-8 encoding for ALL string data on Linux.
    Without this, the ODBC Driver 18 on Linux sends narrow (SQL_CHAR) parameters
    using the C locale, replacing Cyrillic with '?'.
    """
    try:
        import pyodbc
        raw = getattr(dbapi_connection, "driver_connection", dbapi_connection)
        raw.setdecoding(pyodbc.SQL_CHAR, encoding="utf-8")
        raw.setdecoding(pyodbc.SQL_WCHAR, encoding="utf-8")
        raw.setencoding(encoding="utf-8")
    except Exception:
        pass  # Not pyodbc or aioodbc — skip silently

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_all_tables() -> None:
    """Create all tables. Used in tests and initial setup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_engine() -> None:
    """Close all pooled connections. Call on app shutdown."""
    await engine.dispose()
