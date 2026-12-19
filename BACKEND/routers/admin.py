from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
from datetime import datetime

from ..database import get_db
from ..models import Usuario, ResetSenha
from .auth import get_current_usuario  # Reutiliza sua autenticação existente

router = APIRouter(prefix="/admin", tags=["Administração"])


# Função auxiliar: verificar se é administrador
async def verificar_admin(
    usuario_atual: Usuario = Depends(get_current_usuario)
) -> Usuario:
    if not usuario_atual.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado: necessário privilégio de administrador")
    return usuario_atual


# 📊 Visão geral — estatísticas do sistema
@router.get("/resumo")
async def resumo_admin(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(verificar_admin)
):
    total_usuarios = await db.scalar(select(func.count(Usuario.id)))
    usuarios_ativos = await db.scalar(select(func.count(Usuario.id)).where(Usuario.ativo == True))
    
    return {
        "total_usuarios": total_usuarios,
        "usuarios_ativos": usuarios_ativos,
        "administrador": admin.email
    }


# 👥 Listar todos os usuários
@router.get("/usuarios")
async def listar_usuarios(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(verificar_admin)
):
    resultado = await db.execute(
        select(Usuario).order_by(Usuario.data_criacao.desc())
    )
    usuarios = resultado.scalars().all()
    
    return [
        {
            "id": u.id,
            "nome": u.nome,
            "email": u.email,
            "ativo": u.ativo,
            "is_admin": u.is_admin,
            "data_criacao": u.data_criacao.strftime("%d/%m/%Y %H:%M") if u.data_criacao else None
        }
        for u in usuarios
    ]


# 🔑 Tornar usuário administrador
@router.patch("/usuarios/{usuario_id}/tornar-admin")
async def tornar_admin(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(verificar_admin)
):
    usuario = await db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    usuario.is_admin = True
    await db.commit()
    return {"mensagem": f"{usuario.nome} agora é administrador", "usuario_id": usuario_id}


# ❌ Desativar usuário
@router.patch("/usuarios/{usuario_id}/desativar")
async def desativar_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(verificar_admin)
):
    usuario = await db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    if usuario.id == admin.id:
        raise HTTPException(status_code=400, detail="Não pode desativar a si mesmo")
    
    usuario.ativo = False
    await db.commit()
    return {"mensagem": f"Usuário {usuario.nome} desativado com sucesso"}

