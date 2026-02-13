import logging
from typing import Callable

from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession, AsyncEngine
from sqlalchemy.orm import declarative_base

from .models import Expense

Base = declarative_base()

_engine: AsyncEngine | None = None
_async_session_factory: Callable[[], AsyncSession] | None = None
logger = logging.getLogger(__name__)


async def init_db(database_url: str):
    global _engine, _async_session_factory
    logger.info(f"Подключение к базе данных по {database_url}...")

    if _engine is not None:
        raise RuntimeError("База данных уже инициализирована.")

    if database_url.startswith("sqlite"):
        _engine = create_async_engine(
            database_url.replace("sqlite", "sqlite+aiosqlite"),
            pool_pre_ping=True,
            poolclass=NullPool,
        )
    else:
        _engine = create_async_engine(
            database_url,
            pool_pre_ping=True,
            poolclass=NullPool,
        )

    _async_session_factory = async_sessionmaker(bind=_engine, expire_on_commit=False)

    await init_tables()

    logger.info("База данных подключена.")


async def init_tables():
    if _engine is not None:
        async with _engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.create_all,
                tables=[
                    Expense.__table__,
                ]
            )


def get_async_session() -> AsyncSession:
    if _async_session_factory is None:
        raise RuntimeError("База данных не инициализирована. Вызовите init_db() сначала.")
    return _async_session_factory()


class AsyncSessionContext:
    def __init__(self):
        self.session = get_async_session()

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is not None:
                await self.session.rollback()
                logger.warning("Ошибка базы данных")
            else:
                await self.session.commit()
        finally:
            await self.session.close()
