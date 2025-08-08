from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.engine import URL
import ssl
from sqlalchemy import text

from app.settings import settings


# Construir URL de manera segura (credenciales percent-encoded)
DATABASE_URL = URL.create(
    drivername="mysql+aiomysql",
    username=settings.mysql_user,
    password=settings.mysql_password,
    host=settings.mysql_host,
    port=settings.mysql_port,
    database=settings.mysql_db,
)

ssl_context = ssl.create_default_context()

engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=settings.pool_recycle,
    pool_timeout=settings.pool_timeout,
    connect_args={"ssl": ssl_context, "connect_timeout": settings.mysql_connect_timeout},
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False, autocommit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


