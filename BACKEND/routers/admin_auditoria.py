from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from typing import List, Optional
from datetime import datetime, timedelta

from database import get_db
from models import LogAuditoria, Usuario
from auth import get_current_user

router = APIRouter(prefix="/admin/auditoria", tags=["Admin - Auditoria"])

async def get_current_admin(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return current_user


# 📋 Listar logs com filtros
@router.get("/", response_model=List[dict])
async def listar_logs(
    limite: int = 50,
    offset: int = 0,
    acao: Optional[str] = None,
    modulo: Optional[str] = None,
    usuario_id: Optional[int] = None,
    dias: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    query = select(LogAuditoria).order_by(desc(LogAuditoria.data_acao))
    
    if acao:
        query = query.where(LogAuditoria.acao.ilike(f"%{acao}%"))
    if modulo:
        query = query.where(LogAuditoria.modulo == modulo)
    if usuario_id:
        query = query.where(LogAuditoria.usuario_id == usuario_id)
    if dias:
        data_limite = datetime.utcnow() - timedelta(days=dias)
        query = query.where(LogAuditoria.data_acao >= data_limite)
    
    query = query.limit(limite).offset(offset)
    result = await db.execute(query)
    logs = result.scalars().all()
    
    return [
        {
            "id": log.id,
            "usuario_nome": log.usuario_nome,
            "usuario_email": log.usuario_email,
            "acao": log.acao,
            "modulo": log.modulo,
            "detalhes": log.detalhes,
            "ip": log.ip,
            "data_acao": log.data_acao.isoformat() if log.data_acao else None
        }
        for log in logs
    ]


# 📊 Estatísticas dos logs
@router.get("/resumo")
async def resumo_logs(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    total = await db.execute(select(func.count(LogAuditoria.id)))
    ultimas_24h = datetime.utcnow() - timedelta(hours=24)
    ultimas_24h_count = await db.execute(
        select(func.count(LogAuditoria.id)).where(LogAuditoria.data_acao >= ultimas_24h)
    )
    
    return {
        "total_registros": total.scalar_one(),
        "ultimas_24h": ultimas_24h_count.scalar_one()
    }


# 📌 Função auxiliar para registrar logs (usar nas outras rotas)
async def registrar_log(
    db: AsyncSession,
    usuario: Usuario,
    acao: str,
    modulo: str,
    detalhes: dict = None,
    request: Request = None
):
    ip = request.client.host if request else None
    user_agent = request.headers.get("user-agent") if request else None
    
    log = LogAuditoria(
        usuario_id=usuario.id,
        usuario_nome=usuario.nome,
        usuario_email=usuario.email,
        acao=acao,
        modulo=modulo,
        detalhes=detalhes,
        ip=ip,
        user_agent=user_agent
    )
    db.add(log)
    await db.commit()
 
