 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
from app.infrastructure.database import get_db
from app.infrastructure.models import Conversation, Message, User
from app.api.dependencies import get_current_user
from app.schemas.conversation import ConversationResponse, ConversationCreate, MessageResponse, MessageCreate
from app.services.rag_service import RAGService

router = APIRouter()

@router.get("/", response_model=List[ConversationResponse])
def listar_conversas(
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    return db.query(Conversation).filter(
        Conversation.usuario_id == usuario.id
    ).order_by(Conversation.created_at.desc()).all()

@router.post("/", response_model=ConversationResponse, status_code=201)
def criar_conversa(
    dados: ConversationCreate,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    conversa = Conversation(usuario_id=usuario.id, titulo=dados.titulo)
    db.add(conversa)
    db.commit()
    db.refresh(conversa)
    return conversa

@router.delete("/{conversa_id}", status_code=204)
def remover_conversa(
    conversa_id: UUID,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    conversa = db.query(Conversation).filter(
        Conversation.id == conversa_id,
        Conversation.usuario_id == usuario.id
    ).first()
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    db.delete(conversa)
    db.commit()
    return None

@router.get("/{conversa_id}/mensagens", response_model=List[MessageResponse])
def listar_mensagens(
    conversa_id: UUID,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    conversa = db.query(Conversation).filter(
        Conversation.id == conversa_id,
        Conversation.usuario_id == usuario.id
    ).first()
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    return db.query(Message).filter(
        Message.conversa_id == conversa_id
    ).order_by(Message.timestamp).all()

@router.post("/{conversa_id}/mensagens", response_model=MessageResponse, status_code=201)
async def enviar_mensagem(
    conversa_id: UUID,
    dados: MessageCreate,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_current_user)
):
    conversa = db.query(Conversation).filter(
        Conversation.id == conversa_id,
        Conversation.usuario_id == usuario.id
    ).first()
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    
    rag = RAGService()
    resultado = await rag.query(dados.pergunta)
    
    mensagem = Message(
        conversa_id=conversa_id,
        pergunta=dados.pergunta,
        resposta=resultado["resposta"],
        fontes=resultado["fontes"]
    )
    db.add(mensagem)
    db.commit()
    db.refresh(mensagem)
    return mensagem
