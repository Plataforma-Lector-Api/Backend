from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.models import Base

logger = logging.getLogger("lector.sql")

url = make_url(settings.database_url)
connect_args = {}
if url.drivername in {"postgres", "postgresql", "postgresql+asyncpg"}:
    url = url.set(drivername="postgresql+asyncpg")
    query = dict(url.query)
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    if sslmode is not None:
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise ValueError("PostgreSQL cloud requiere SSL verificado")
        connect_args["ssl"] = True
    url = url.set(query=query)
if settings.is_production and url.get_backend_name() != "postgresql":
    raise ValueError("Producción requiere DATABASE_URL de PostgreSQL")

engine = create_async_engine(
    url,
    echo=settings.sql_echo,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_sql_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


async def init_sql() -> None:
    """Crea las tablas relacionales si no existen.

    Para el alcance de la Entrega 3 se usa create_all; en producción se puede
    reemplazar por Alembic sin cambiar los modelos.
    """
    if not settings.auto_create_sql:
        return
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    logger.info("Esquema PostgreSQL/SQL verificado")


async def ping_sql() -> None:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))


async def close_sql() -> None:
    await engine.dispose()
    logger.info("Conexión SQL cerrada")
