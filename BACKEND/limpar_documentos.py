import argparse
import asyncio

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal, engine
from models import Documento, ParteDocumento


async def apagar_registros_de_documentos(session: AsyncSession) -> int:
    quantidade = await session.scalar(
        select(func.count()).select_from(Documento)
    ) or 0

    await session.execute(
        delete(ParteDocumento).where(
            ParteDocumento.documento_id.in_(select(Documento.id))
        )
    )
    await session.execute(delete(Documento))
    return quantidade


async def main(execute: bool) -> None:
    try:
        async with AsyncSessionLocal() as session:
            quantidade = await session.scalar(
                select(func.count()).select_from(Documento)
            ) or 0
            print(f"Registros de documentos encontrados: {quantidade}")

            if not execute:
                print("Prévia apenas. Use --execute para iniciar a limpeza.")
                return

            confirmacao = input(
                "Digite APAGAR TODOS OS DOCUMENTOS para confirmar: "
            ).strip()
            if confirmacao != "APAGAR TODOS OS DOCUMENTOS":
                print("Confirmação não reconhecida; nenhum registro foi removido.")
                return

            removidos = await apagar_registros_de_documentos(session)
            await session.commit()
            print(f"Registros removidos: {removidos}")
            print("Arquivos locais e do Cloudinary não foram apagados.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Remove todos os registros de documentos do banco de dados."
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Executa a limpeza após uma confirmação digitada.",
    )
    args = parser.parse_args()
    asyncio.run(main(args.execute))
