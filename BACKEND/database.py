from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from base import Base
from dotenv import load_dotenv
import os
from typing import AsyncGenerator
from routers.conversas_models import Conversa, Mensagem


load_dotenv()

# ✅ Se a variável não existir ou estiver vazia → usa SQLite automaticamente
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite+aiosqlite:///./docmind.db"

if DATABASE_URL.startswith("postgresql+asyncpg://"):
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        connect_args={"ssl": "require"},
    )
else:
    engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def _ensure_document_columns(connection: AsyncConnection) -> None:
    columns = await connection.run_sync(
        lambda sync_connection: {
            column["name"]
            for column in inspect(sync_connection).get_columns("documentos")
        }
    )
    column_definitions = {
        "conteudo": "TEXT",
        "arquivo_url": "VARCHAR",
        "cloudinary_public_id": "VARCHAR",
        "status": "VARCHAR(30) NOT NULL DEFAULT 'pendente'",
    }
    for column_name, column_type in column_definitions.items():
        if column_name not in columns:
            await connection.execute(
                text(
                    f"ALTER TABLE documentos ADD COLUMN {column_name} {column_type}"
                )
            )
            print(f"✅ Coluna '{column_name}' adicionada à tabela documentos.")


async def init_db():
    # Destructive reset requires both explicit development mode and opt-in.
    reset_on_startup = (
        os.getenv("APP_ENV", "").strip().lower() == "development"
        and os.getenv("RESET_DATABASE_ON_STARTUP", "").strip().lower() == "true"
    )

    async with engine.begin() as conn:
        if reset_on_startup:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        else:
            await conn.run_sync(Base.metadata.create_all)
            await _ensure_document_columns(conn)

    if reset_on_startup:
        print("✅ Banco de dados recriado com sucesso!")

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
