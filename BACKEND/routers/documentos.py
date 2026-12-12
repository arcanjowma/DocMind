from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import BackgroundTasks, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from typing import Optional
import os
import tempfile
from urllib.parse import urlparse

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from starlette.concurrency import run_in_threadpool

from database import get_db
from models import Usuario, Documento, Categoria
from auth import get_current_user
from services.cloudinary_service import enviar_para_cloudinary, excluir_do_cloudinary
from services.rag_service import extrair_texto_pdf, salvar_no_vetor_store


router = APIRouter(prefix="/documentos", tags=["Documentos"])


async def _baixar_arquivo_cloud(url: str, nome_arquivo: str) -> Response:
    parsed_url = urlparse(url)
    if parsed_url.scheme != "https" or parsed_url.hostname != "res.cloudinary.com":
        raise HTTPException(status_code=502, detail="URL de arquivo Cloudinary inválida")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resposta = await client.get(url)
            resposta.raise_for_status()
    except httpx.HTTPError as erro:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível baixar o arquivo do Cloudinary",
        ) from erro

    return Response(
        content=resposta.content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nome_arquivo}"'},
    )


@router.post("/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    arquivo: UploadFile = File(...),
    categoria_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    nome_arquivo = arquivo.filename or "documento.pdf"
    conteudo_arquivo = await arquivo.read()
    caminho_temp = ""
    resultado_cloud = None

    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as arquivo_temp:
            arquivo_temp.write(conteudo_arquivo)
            caminho_temp = arquivo_temp.name

        resultado_cloud = await run_in_threadpool(
            enviar_para_cloudinary,
            caminho_temp,
            pasta_usuario=str(usuario_atual.id),
        )
        if not resultado_cloud.get("sucesso"):
            raise HTTPException(
                status_code=502,
                detail=resultado_cloud.get("erro", "Falha ao enviar arquivo ao Cloudinary"),
            )

        texto_pdf = await run_in_threadpool(extrair_texto_pdf, caminho_temp)
        novo_doc = Documento(
            titulo=nome_arquivo,
            nome_arquivo=nome_arquivo,
            arquivo_caminho=resultado_cloud["url"],
            tamanho=len(conteudo_arquivo),
            paginas=None,
            resumo=None,
            conteudo=texto_pdf,
            arquivo_url=resultado_cloud["url"],
            cloudinary_public_id=resultado_cloud["public_id"],
            status="processado" if texto_pdf else "pendente",
            usuario_id=usuario_atual.id,
            categoria_id=categoria_id,
            processado=bool(texto_pdf),
        )

        db.add(novo_doc)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            excluido = await run_in_threadpool(
                excluir_do_cloudinary,
                resultado_cloud["public_id"],
            )
            if not excluido:
                print("Falha ao remover do Cloudinary após erro ao salvar no banco.")
            raise

        print(f"✅ Documento salvo com {len(texto_pdf)} caracteres de conteúdo")
        doc_id = novo_doc.id
        await db.refresh(novo_doc)
    finally:
        if caminho_temp and os.path.exists(caminho_temp):
            os.remove(caminho_temp)
    
    # ✅ Indexa o PDF em SEGUNDO PLANO para não travar o upload
    def indexar_arquivo():
        try:
            if texto_pdf:
                salvar_no_vetor_store(doc_id, texto_pdf, categoria_id)
        except Exception as e:
            print(f"⚠️ Erro ao indexar: {e}")
    
    background_tasks.add_task(indexar_arquivo)
    
    return {"mensagem": "✅ Arquivo enviado com sucesso!", "id": doc_id}



@router.get("")
async def listar_documentos(
    categoria_id: Optional[int] = None,  # ✅ Novo: filtro opcional
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    query = select(Documento).where(Documento.usuario_id == usuario_atual.id)
    
    # ✅ Se informou categoria, filtra
    if categoria_id:
        query = query.where(Documento.categoria_id == categoria_id)
    
    # Ordena por mais recente primeiro
    query = query.order_by(Documento.data_criacao.desc())
    
    resultado = await db.execute(query)
    documentos = resultado.scalars().all()
    return {"documentos": documentos}





@router.get("/{doc_id}")
async def obter_documento(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    result = await db.execute(
        select(Documento)
        .where(Documento.id == doc_id, Documento.usuario_id == usuario_atual.id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    return {
        "id": doc.id,
        "titulo": doc.titulo or doc.nome_arquivo,
        "nome_arquivo": doc.nome_arquivo,
        "arquivo_caminho": doc.arquivo_caminho,
        "tamanho": doc.tamanho,
        "paginas": doc.paginas,
        "resumo": doc.resumo,
        "categoria_id": doc.categoria_id,
        "processado": doc.processado,
        "data_criacao": doc.data_criacao
    }


@router.get("/{doc_id}/download")
async def baixar_documento(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    result = await db.execute(
        select(Documento)
        .where(Documento.id == doc_id, Documento.usuario_id == usuario_atual.id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    if doc.arquivo_url:
        return await _baixar_arquivo_cloud(doc.arquivo_url, doc.nome_arquivo)
    if not doc.arquivo_caminho or not os.path.exists(doc.arquivo_caminho):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado no servidor")
    
    return FileResponse(
        path=doc.arquivo_caminho,
        filename=doc.nome_arquivo,
        media_type="application/pdf"
    )


@router.delete("/{doc_id}")
async def excluir_documento(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    result = await db.execute(
        select(Documento)
        .where(Documento.id == doc_id, Documento.usuario_id == usuario_atual.id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    if doc.cloudinary_public_id:
        excluido = await run_in_threadpool(
            excluir_do_cloudinary,
            doc.cloudinary_public_id,
        )
        if not excluido:
            raise HTTPException(status_code=502, detail="Não foi possível excluir o arquivo do Cloudinary")
    elif doc.arquivo_caminho and os.path.exists(doc.arquivo_caminho):
        os.remove(doc.arquivo_caminho)
    
    await db.delete(doc)
    await db.commit()
    
    return {"mensagem": "✅ Documento excluído com sucesso!"}

@router.get("/dashboard/resumo")
async def dashboard_resumo(
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    from sqlalchemy import func, select
    
    # Total de documentos
    total = await db.scalar(
        select(func.count(Documento.id)).where(Documento.usuario_id == usuario.id)
    )
    
    # Processados
    processados = await db.scalar(
        select(func.count(Documento.id))
        .where(Documento.usuario_id == usuario.id)
        .where(Documento.processado == True)
    )
    
    # Sem categoria
    sem_categoria = await db.scalar(
        select(func.count(Documento.id))
        .where(Documento.usuario_id == usuario.id)
        .where(Documento.categoria_id == None)
    )
    
    # Por categoria — mais simples
    categorias_result = await db.execute(
        select(Categoria).where(Categoria.usuario_id == usuario.id)
    )
    categorias = categorias_result.scalars().all()
    
    por_categoria = []
    for cat in categorias:
        qtd = await db.scalar(
            select(func.count(Documento.id))
            .where(Documento.usuario_id == usuario.id)
            .where(Documento.categoria_id == cat.id)
        )
        por_categoria.append({"nome": cat.nome, "quantidade": qtd or 0})
    
    # Mais acessados
    mais_acessados_result = await db.execute(
        select(Documento)
        .where(Documento.usuario_id == usuario.id)
        .order_by(Documento.acessos.desc() if hasattr(Documento, 'acessos') else Documento.data_criacao.desc())
        .limit(5)
    )
    mais_acessados = mais_acessados_result.scalars().all()
    
    return {
        "total_documentos": total or 0,
        "processados": processados or 0,
        "a_processar": (total or 0) - (processados or 0),
        "sem_categoria": sem_categoria or 0,
        "por_categoria": por_categoria,
        "mais_acessados": [
            {
                "id": d.id,
                "nome_arquivo": d.nome_arquivo,
                "acessos": getattr(d, 'acessos', 0) or 0
            } for d in mais_acessados
        ]
    }

# ✅ BAIXAR DOCUMENTO
@router.get("/{documento_id}/baixar")
async def baixar_documento(
    documento_id: int,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    resultado = await db.execute(
        select(Documento).where(
            Documento.id == documento_id,
            Documento.usuario_id == usuario_atual.id
        )
    )
    documento = resultado.scalar_one_or_none()
    
    if not documento:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    if documento.arquivo_url:
        return await _baixar_arquivo_cloud(
            documento.arquivo_url,
            documento.nome_arquivo,
        )
    if not documento.arquivo_caminho or not os.path.exists(documento.arquivo_caminho):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado no servidor")
    
    with open(documento.arquivo_caminho, "rb") as f:
        conteudo = f.read()
    
    return Response(
        content=conteudo,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{documento.nome_arquivo}"'
        }
    )

@router.post("/{doc_id}/acessar")
async def registrar_acesso(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    documento = await db.get(Documento, doc_id)
    if not documento or documento.usuario_id != usuario.id:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    documento.acessos = (documento.acessos or 0) + 1
    await db.commit()
    return {"sucesso": True, "acessos": documento.acessos}

@router.get("/busca/texto")
async def buscar_texto_nos_documentos(
    termo: str = Query(..., min_length=2, description="Texto para buscar nos documentos"),
    categoria_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    """Busca um termo dentro do conteúdo dos documentos processados"""
    
    # Base de documentos do usuário
    query = select(Documento).where(Documento.usuario_id == usuario.id)
    
    if categoria_id:
        query = query.where(Documento.categoria_id == categoria_id)
    
    resultado = await db.execute(query)
    documentos = resultado.scalars().all()
    
    # Busca o termo no conteúdo/resumo de cada documento
    encontrados = []
    termo_minusculo = termo.lower()
    
    for doc in documentos:
        trecho_encontrado = None
        numero_ocorrencias = 0
        
        # Busca no resumo (ou conteúdo processado, se tiver)
        conteudo_busca = doc.resumo or ""
        
        if conteudo_busca:
            indice = conteudo_busca.lower().find(termo_minusculo)
            if indice != -1:
                numero_ocorrencias = conteudo_busca.lower().count(termo_minusculo)
                # Pega um trecho ao redor do termo encontrado
                inicio = max(0, indice - 50)
                fim = min(len(conteudo_busca), indice + len(termo) + 50)
                trecho_encontrado = "..." + conteudo_busca[inicio:fim] + "..."
        
        if trecho_encontrado or numero_ocorrencias > 0:
            encontrados.append({
                "id": doc.id,
                "nome_arquivo": doc.nome_arquivo,
                "trecho": trecho_encontrado,
                "ocorrencias": numero_ocorrencias,
                "categoria_id": doc.categoria_id
            })
    
    return {
        "termo_buscado": termo,
        "total_encontrados": len(encontrados),
        "resultados": encontrados
    }




