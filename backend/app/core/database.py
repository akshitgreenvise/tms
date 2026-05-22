from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_async_engine(settings.database_url, echo=settings.debug)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if engine.url.get_backend_name() == "sqlite":
            await _apply_sqlite_compat_migrations(conn)


async def _apply_sqlite_compat_migrations(conn) -> None:
    organization_columns = {
        row[1]
        for row in (await conn.execute(text("PRAGMA table_info(organizations)"))).fetchall()
    }
    if "logo_url" not in organization_columns:
        await conn.execute(text("ALTER TABLE organizations ADD COLUMN logo_url VARCHAR(512)"))
