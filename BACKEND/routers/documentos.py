from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from services.rag_service import extrair_texto_pdf, salvar_no_vetor_store
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional, List
import os
import shutil
from datetime import datetime
from database import get_db
from models import Usuario, Documento, Categoria
from schemas import DocumentoResponse  # ✅ Aqui!
from auth import get_current_user


router = APIRouter(prefix="/documentos", tags=["Documentos"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    arquivo: UploadFile = File(...),
    categoria_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    # Cria o caminho seguro do arquivo
    nome_seguro = arquivo.filename.replace(" ", "_")
    caminho_completo = os.path.join(UPLOAD_DIR, nome_seguro)
    
    # Salva o arquivo na pasta
    with open(caminho_completo, "wb") as f:
        shutil.copyfileobj(arquivo.file, f)
    
    # Cria o registro no banco
    novo_doc = Documento(
        titulo=arquivo.filename,
        nome_arquivo=arquivo.filename,
        arquivo_caminho=caminho_completo,
        tamanho=os.path.getsize(caminho_completo),
        paginas=None,
        resumo=None,
        usuario_id=usuario_atual.id,
        categoria_id=categoria_id,
        processado=True
    )
    
    db.add(novo_doc)
    await db.commit()
    
    # ✅ PEGUE O ID ANTES do refresh ou fechamento da sessão
    doc_id = novo_doc.id
    doc_nome = novo_doc.nome_arquivo
    
    await db.refresh(novo_doc)
    
    # ✅ Indexa o PDF em SEGUNDO PLANO para não travar o upload
    def indexar_arquivo():
        try:
            from services.rag_service import extrair_texto_pdf, salvar_no_vetor_store
            texto_pdf = extrair_texto_pdf(caminho_completo)
            if texto_pdf:
                salvar_no_vetor_store(doc_id, doc_nome, texto_pdf)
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
    from fastapi.responses import FileResponse
    
    result = await db.execute(
        select(Documento)
        .where(Documento.id == doc_id, Documento.usuario_id == usuario_atual.id)
    )
    doc = result.scalar_one_or_none()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    if not os.path.exists(doc.arquivo_caminho):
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
    
    if os.path.exists(doc.arquivo_caminho):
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



from fastapi import Response
import os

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
    
    if not os.path.exists(documento.arquivo_caminho):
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




