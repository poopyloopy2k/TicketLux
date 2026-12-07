import asyncio
import logging
from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import DATABASE_URL

logger = logging.getLogger("event-service")

engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_db(retries: int = 30, delay: float = 2.0) -> None:
    """Создаёт таблицы. Повторяет попытки, пока PostgreSQL не станет доступен."""
    from app import models  # noqa: F401  (регистрация моделей в metadata)

    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
                # Additive migration: preserves existing rows and PostgreSQL volume.
                await connection.execute(text("ALTER TABLE events ADD COLUMN IF NOT EXISTS venue_address VARCHAR(300) NOT NULL DEFAULT ''"))
                await connection.execute(text("ALTER TABLE events ADD COLUMN IF NOT EXISTS layout_type VARCHAR(32) NOT NULL DEFAULT 'concert'"))
                await connection.execute(text("CREATE INDEX IF NOT EXISTS ix_events_layout_type ON events (layout_type)"))
            logger.info("База данных готова (попытка %s)", attempt)
            return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            logger.warning("БД недоступна (%s/%s): %s", attempt, retries, exc)
            await asyncio.sleep(delay)
    raise RuntimeError(f"Не удалось подключиться к базе данных: {last_error}")
