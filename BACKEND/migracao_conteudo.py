import asyncio

from sqlalchemy import inspect, text

from database import engine


async def migrar_conteudo() -> None:
    try:
        async with engine.begin() as connection:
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
                print("✅ Coluna 'conteudo' adicionada.")
            else:
                print("ℹ️ A coluna 'conteudo' já existe.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(migrar_conteudo())
