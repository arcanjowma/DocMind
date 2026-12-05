import asyncio
import os
import sys
from pathlib import Path

from sqlalchemy import inspect, text

PROJECT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = PROJECT_DIR / "BACKEND"
sys.path.insert(0, str(PROJECT_DIR))
os.chdir(BACKEND_DIR)

from BACKEND.database import engine

async def adicionar_coluna():
    async with engine.begin() as conn:
        if conn.dialect.name == "sqlite":
            colunas = await conn.run_sync(
                lambda sync_conn: {
                    coluna["name"]
                    for coluna in inspect(sync_conn).get_columns("documentos")
                }
            )
            if "acessos" in colunas:
                print("Column 'acessos' already exists; no change needed.")
                return

            await conn.execute(
                text("ALTER TABLE documentos ADD COLUMN acessos INTEGER NOT NULL DEFAULT 0")
            )
        elif conn.dialect.name == "postgresql":
            await conn.execute(text("ALTER TABLE documentos ADD COLUMN IF NOT EXISTS acessos INTEGER DEFAULT 0 NOT NULL"))
        else:
            raise RuntimeError(f"Dialeto de banco não suportado: {conn.dialect.name}")

        print("Column 'acessos' added successfully.")

asyncio.run(adicionar_coluna())


