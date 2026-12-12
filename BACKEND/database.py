from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from dotenv import load_dotenv
import os
from typing import AsyncGenerator

load_dotenv()

# ✅ Se a variável não existir ou estiver vazia → usa SQLite automaticamente
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite+aiosqlite:///./docmind.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def _ensure_document_content_column(connection: AsyncConnection) -> None:
    columns = await connection.run_sync(
        lambda sync_connection: {
            column["name"]
            for column in inspect(sync_connection).get_columns("documentos")
        }
    )
    if "conteudo" not in columns:
        await connection.execute(
            text("ALTER TABLE documentos ADD COLUMN conteudo TEXT")
        )


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _ensure_document_content_column(conn)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
