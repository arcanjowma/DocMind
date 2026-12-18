from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime
from pydantic import BaseModel
from typing import List, Literal, Optional

from database import get_db
from routers.usuarios import Usuario
from auth import get_current_user
from .conversas_models import Conversa, Mensagem


router = APIRouter(prefix="/conversas", tags=["Conversas"])


# ─── Schemas ───
class ConversaCreate(BaseModel):
    titulo: Optional[str] = "Nova conversa"


class ConversaUpdate(BaseModel):
    titulo: str


class MensagemCreate(BaseModel):
    conteudo: str
    remetente: Literal["usuario", "assistente"] = "usuario"
    documento_id: Optional[int] = None


class ConversaResp(BaseModel):
    id: int
    titulo: str
    criada_em: datetime
    atualizada_em: Optional[datetime]
    ultima_mensagem: Optional[str] = None
    
    class Config:
        from_attributes = True


class MensagemResp(BaseModel):
    id: int
    remetente: str
    conteudo: str
    enviada_em: datetime
    documento_id: Optional[int]
    
    class Config:
        from_attributes = True


# ─── Criar conversa nova ───
@router.post("/nova", response_model=ConversaResp)
async def criar_conversa(
    dados: ConversaCreate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    conversa = Conversa(usuario_id=usuario.id, titulo=dados.titulo)
    db.add(conversa)
    await db.commit()
    await db.refresh(conversa)
    return conversa


# ─── Listar todas as conversas do usuário ───
@router.get("/", response_model=List[ConversaResp])
async def listar_conversas(
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    result = await db.execute(
        select(Conversa)
        .where(Conversa.usuario_id == usuario.id)
        .order_by(desc(Conversa.atualizada_em))
    )
    conversas = result.scalars().all()
    
    lista = []
    for c in conversas:
        ultima = await db.scalar(
            select(Mensagem)
            .where(Mensagem.conversa_id == c.id)
            .order_by(desc(Mensagem.enviada_em))
        )
        ultimo_texto = ultima.conteudo[:40] + "..." if ultima else None
        lista.append(ConversaResp(
            id=c.id, titulo=c.titulo, criada_em=c.criada_em,
            atualizada_em=c.atualizada_em, ultima_mensagem=ultimo_texto
        ))
    return lista


# ─── Renomear conversa ───
@router.put("/{conversa_id}", response_model=ConversaResp)
async def renomear_conversa(
    conversa_id: int,
    dados: ConversaUpdate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    conversa = await db.scalar(
        select(Conversa).where(
            Conversa.id == conversa_id,
            Conversa.usuario_id == usuario.id
        )
    )
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")

    titulo = dados.titulo.strip()
    if not titulo:
        raise HTTPException(status_code=422, detail="O nome da conversa não pode ficar vazio")

    conversa.titulo = titulo
    conversa.atualizada_em = datetime.utcnow()
    await db.commit()
    await db.refresh(conversa)
    return conversa


# ─── Ver mensagens de uma conversa ───
@router.get("/{conversa_id}/mensagens", response_model=List[MensagemResp])
async def ver_mensagens(
    conversa_id: int,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    conversa = await db.scalar(
        select(Conversa).where(Conversa.id == conversa_id, Conversa.usuario_id == usuario.id)
    )
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    
    result = await db.execute(
        select(Mensagem)
        .where(Mensagem.conversa_id == conversa_id)
        .order_by(Mensagem.enviada_em)
    )
    return result.scalars().all()


# ─── Salvar mensagem nova ───
@router.post("/{conversa_id}/mensagens", response_model=MensagemResp)
async def salvar_mensagem(
    conversa_id: int,
    dados: MensagemCreate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    conversa = await db.scalar(
        select(Conversa).where(Conversa.id == conversa_id, Conversa.usuario_id == usuario.id)
    )
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    
    mensagem = Mensagem(
        conversa_id=conversa_id,
        remetente=dados.remetente,
        conteudo=dados.conteudo,
        documento_id=dados.documento_id
    )
    db.add(mensagem)
    conversa.atualizada_em = datetime.utcnow()
    await db.commit()
    await db.refresh(mensagem)
    return mensagem


# ─── Excluir conversa ───
@router.delete("/{conversa_id}")
async def excluir_conversa(
    conversa_id: int,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    conversa = await db.scalar(
        select(Conversa).where(Conversa.id == conversa_id, Conversa.usuario_id == usuario.id)
    )
    if not conversa:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    await db.delete(conversa)
    await db.commit()
    return {"ok": True}
