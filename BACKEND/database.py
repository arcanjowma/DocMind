from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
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
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if (
    len(DATABASE_URL) >= 2
    and DATABASE_URL[0] == DATABASE_URL[-1]
    and DATABASE_URL[0] in {"'", '"'}
):
    DATABASE_URL = DATABASE_URL[1:-1].strip()
DATABASE_URL = DATABASE_URL or "sqlite+aiosqlite:///./docmind.db"

try:
    database_url = make_url(DATABASE_URL)
except ArgumentError as erro:
    raise ValueError(
        "DATABASE_URL inválida. No Render, use a chave DATABASE_URL e informe "
        "somente a URL, por exemplo "
        "postgresql://USUARIO:SENHA@HOST:5432/BANCO?sslmode=require, sem aspas "
        "ou o prefixo 'DATABASE_URL='. Codifique caracteres especiais nas credenciais."
    ) from erro
connect_args = {}
if database_url.drivername.startswith("postgres"):
    query = dict(database_url.query)
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    if sslmode is not None:
        query.setdefault("ssl", sslmode)
    database_url = database_url.set(
        drivername="postgresql+asyncpg",
        query=query,
    )
    connect_args = {
        "server_settings": {
            "jit": "off",
            "search_path": "docmind,public",
        }
    }
    if "ssl" not in query:
        connect_args["ssl"] = "require"

engine = create_async_engine(
    database_url,
    echo=False,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
)
if database_url.drivername.startswith("sqlite"):
    engine = engine.execution_options(
        schema_translate_map={"docmind": None}
    )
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


async def init_db():
    async with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            await conn.execute(text("CREATE SCHEMA IF NOT EXISTS docmind"))
        await conn.run_sync(Base.metadata.create_all)
        await _ensure_conversation_columns(conn)
        await _ensure_message_columns(conn)
        await _ensure_document_columns(conn)
    print("✅ Banco pronto! Tabelas verificadas.")

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

