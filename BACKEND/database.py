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

_DATABASE_RESET_MARKER_TABLE = "_docmind_one_time_reset_complete"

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


async def _ensure_conversation_columns(connection: AsyncConnection) -> None:
    if connection.dialect.name == "postgresql":
        await connection.execute(
            text(
                "ALTER TABLE conversas "
                "ADD COLUMN IF NOT EXISTS criada_em "
                "TIMESTAMP WITH TIME ZONE DEFAULT NOW()"
            )
        )
        await connection.execute(
            text(
                "ALTER TABLE conversas "
                "ADD COLUMN IF NOT EXISTS atualizada_em "
                "TIMESTAMP WITH TIME ZONE"
            )
        )
        return

    if connection.dialect.name != "sqlite":
        raise RuntimeError(
            f"Unsupported database dialect for conversation migration: "
            f"{connection.dialect.name}"
        )

    columns = await connection.run_sync(
        lambda sync_connection: {
            column["name"]
            for column in inspect(sync_connection).get_columns("conversas")
        }
    )
    if "criada_em" not in columns:
        await connection.execute(
            text("ALTER TABLE conversas ADD COLUMN criada_em DATETIME")
        )
        await connection.execute(
            text(
                "UPDATE conversas SET criada_em = CURRENT_TIMESTAMP "
                "WHERE criada_em IS NULL"
            )
        )
        print("✅ Coluna 'criada_em' adicionada à tabela conversas.")

    if "atualizada_em" not in columns:
        await connection.execute(
            text("ALTER TABLE conversas ADD COLUMN atualizada_em DATETIME")
        )
        print("✅ Coluna 'atualizada_em' adicionada à tabela conversas.")


async def _ensure_message_columns(connection: AsyncConnection) -> None:
    if connection.dialect.name == "postgresql":
        await connection.execute(
            text(
                "ALTER TABLE mensagens "
                "ADD COLUMN IF NOT EXISTS remetente VARCHAR"
            )
        )
        await connection.execute(
            text(
                "UPDATE mensagens SET remetente = 'usuario' "
                "WHERE remetente IS NULL"
            )
        )
        await connection.execute(
            text(
                "ALTER TABLE mensagens "
                "ALTER COLUMN remetente SET DEFAULT 'usuario'"
            )
        )
        await connection.execute(
            text(
                "ALTER TABLE mensagens "
                "ALTER COLUMN remetente SET NOT NULL"
            )
        )
        await connection.execute(
            text(
                "ALTER TABLE mensagens "
                "ADD COLUMN IF NOT EXISTS enviada_em "
                "TIMESTAMP WITH TIME ZONE DEFAULT NOW()"
            )
        )
        await connection.execute(
            text(
                "UPDATE mensagens SET enviada_em = NOW() "
                "WHERE enviada_em IS NULL"
            )
        )
        await connection.execute(
            text(
                "ALTER TABLE mensagens "
                "ALTER COLUMN enviada_em SET DEFAULT NOW()"
            )
        )
        return

    if connection.dialect.name != "sqlite":
        raise RuntimeError(
            f"Unsupported database dialect for message migration: "
            f"{connection.dialect.name}"
        )

    columns = await connection.run_sync(
        lambda sync_connection: {
            column["name"]
            for column in inspect(sync_connection).get_columns("mensagens")
        }
    )
    if "remetente" not in columns:
        await connection.execute(
            text(
                "ALTER TABLE mensagens ADD COLUMN "
                "remetente VARCHAR NOT NULL DEFAULT 'usuario'"
            )
        )
        print("✅ Coluna 'remetente' adicionada à tabela mensagens.")
    else:
        await connection.execute(
            text(
                "UPDATE mensagens SET remetente = 'usuario' "
                "WHERE remetente IS NULL"
            )
        )

    if "enviada_em" not in columns:
        await connection.execute(
            text("ALTER TABLE mensagens ADD COLUMN enviada_em DATETIME")
        )
        print("✅ Coluna 'enviada_em' adicionada à tabela mensagens.")
    await connection.execute(
        text(
            "UPDATE mensagens SET enviada_em = CURRENT_TIMESTAMP "
            "WHERE enviada_em IS NULL"
        )
    )


async def _one_time_reset_completed(connection: AsyncConnection) -> bool:
    table_names = await connection.run_sync(
        lambda sync_connection: inspect(sync_connection).get_table_names()
    )
    return _DATABASE_RESET_MARKER_TABLE in table_names


async def _record_one_time_reset(connection: AsyncConnection) -> None:
    await connection.execute(
        text(
            f"CREATE TABLE {_DATABASE_RESET_MARKER_TABLE} "
            "(id INTEGER PRIMARY KEY)"
        )
    )
    await connection.execute(
        text(
            f"INSERT INTO {_DATABASE_RESET_MARKER_TABLE} (id) VALUES (1)"
        )
    )


async def _initialize_schema(connection: AsyncConnection) -> None:
    await connection.run_sync(Base.metadata.create_all)
    await _ensure_conversation_columns(connection)
    await _ensure_message_columns(connection)
    await _ensure_document_columns(connection)


async def init_db():
    app_environment = os.getenv("APP_ENV", "").strip().lower()
    reset_setting = os.getenv("RESET_DATABASE_ON_STARTUP", "").strip().lower()
    reset_on_startup = (
        app_environment == "development"
        and reset_setting == "true"
    )
    reset_once = (
        app_environment == "production"
        and os.getenv("RESET_DATABASE_ON_STARTUP_ONCE", "").strip().lower() == "true"
    )

    async with engine.begin() as conn:
        if reset_once and conn.dialect.name == "postgresql":
            await conn.execute(text("SELECT pg_advisory_xact_lock(726190561234)"))

        if reset_once and not await _one_time_reset_completed(conn):
            print("⚠️ Executando o reset único do banco de dados.")
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
            await _record_one_time_reset(conn)
            print("✅ Reset único concluído; o marcador impedirá repetições.")
        elif reset_on_startup:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        else:
            await _initialize_schema(conn)

    print("✅ Banco de dados pronto!")

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
