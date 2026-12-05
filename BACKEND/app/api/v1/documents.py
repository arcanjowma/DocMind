 
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from app.infrastructure.database import get_db
from app.infrastructure.models import Document, User
from app.api.dependencies import get_current_user
from app.schemas.document import DocumentResponse
from app.services.document_service import salvar_e_processar_pdf

router = APIRouter()

@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_pdf(
    arquivo: UploadFile = File(...),
    categoria_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    if not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Apenas arquivos PDF são permitidos")
    
    documento = await salvar_e_processar_pdf(arquivo, usuario.id, categoria_id)
    return documento

@router.get("/", response_model=List[DocumentResponse])
def listar_meus_documentos(
    categoria_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    query = db.query(Document).filter(Document.usuario_id == usuario.id)
    if categoria_id:
        query = query.filter(Document.categoria_id == categoria_id)
    return query.order_by(Document.data_upload.desc()).all()

@router.delete("/{documento_id}", status_code=204)
def remover_documento(
    documento_id: UUID,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    documento = db.query(Document).filter(
        Document.id == documento_id,
        Document.usuario_id == usuario.id
    ).first()
    if not documento:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    db.delete(documento)
    db.commit()
    return None
