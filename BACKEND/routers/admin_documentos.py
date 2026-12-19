import os
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from typing import List
from starlette.concurrency import run_in_threadpool

from database import get_db
from models import Documento, Usuario
from auth import get_current_user
from routers.admin_auditoria import registrar_log
from services.cloudinary_service import excluir_do_cloudinary

router = APIRouter(prefix="/admin/documentos", tags=["Admin - Documentos"])

async def get_current_admin(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return current_user


# 📋 Listar TODOS os documentos do sistema
@router.get("/", response_model=List[dict])
async def listar_todos_documentos(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin),
    limite: int = 100,
    offset: int = 0
):
    result = await db.execute(
        select(Documento, Usuario.nome.label("usuario_nome"), Usuario.email.label("usuario_email"))
        .join(Usuario, Documento.usuario_id == Usuario.id)
        .order_by(desc(Documento.data_criacao))
        .limit(limite)
        .offset(offset)
    )
    
    documentos = result.all()
    
    return [
        {
            "id": doc.Documento.id,
            "nome_arquivo": doc.Documento.nome_arquivo,
            "url": doc.Documento.arquivo_url or doc.Documento.arquivo_caminho,
            "tamanho": doc.Documento.tamanho,
            "tipo": os.path.splitext(doc.Documento.nome_arquivo)[1].lstrip("."),
            "categoria_id": doc.Documento.categoria_id,
            "processado": doc.Documento.processado,
            "data_upload": (
                doc.Documento.data_criacao.isoformat()
                if doc.Documento.data_criacao
                else None
            ),
            "usuario_id": doc.Documento.usuario_id,
            "usuario_nome": doc.usuario_nome,
            "usuario_email": doc.usuario_email
        }
        for doc in documentos
    ]


# 📊 Estatísticas gerais de documentos
@router.get("/estatisticas")
async def estatisticas_documentos(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    total = await db.scalar(select(func.count(Documento.id))) or 0
    processados = (
        await db.scalar(
            select(func.count(Documento.id)).where(Documento.processado.is_(True))
        )
        or 0
    )
    
    return {
        "total_documentos": total,
        "processados_com_ia": processados,
        "a_processar": total - processados,
    }


# ❌ Excluir qualquer documento do sistema
@router.delete("/{doc_id}")
async def excluir_documento_admin(
    doc_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    doc = await db.get(Documento, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")

    documento_id = doc.id
    nome_arquivo = doc.nome_arquivo
    usuario_dono = await db.scalar(
        select(Usuario.email).where(Usuario.id == doc.usuario_id)
    )
    
    avisos = []
    if doc.cloudinary_public_id:
        excluido = await run_in_threadpool(
            excluir_do_cloudinary,
            doc.cloudinary_public_id,
        )
        if not excluido:
            avisos.append("O Cloudinary não confirmou a exclusão do arquivo.")
    elif doc.arquivo_caminho and os.path.isfile(doc.arquivo_caminho):
        try:
            os.remove(doc.arquivo_caminho)
        except OSError:
            avisos.append("O arquivo local não pôde ser removido.")

    await db.delete(doc)
    await registrar_log(
        db=db,
        usuario=admin,
        acao=f"Excluiu o documento: {nome_arquivo}",
        modulo="documentos",
        detalhes={
            "documento_id": documento_id,
            "nome_arquivo": nome_arquivo,
            "usuario_dono": usuario_dono,
        },
        request=request,
    )
    await db.commit()
    return {
        "sucesso": True,
        "mensagem": "Documento excluído",
        "avisos": avisos,
    }
 
