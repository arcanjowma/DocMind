from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from database import get_db
from models import Usuario
from auth import get_current_user  # seu sistema de auth existente
from routers.admin_auditoria import registrar_log

router = APIRouter(prefix="/admin/usuarios", tags=["Admin - Usuários"])

# Verifica se é administrador
async def get_current_admin(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return current_user


# 📋 Listar todos os usuários
@router.get("/", response_model=List[dict])
async def listar_usuarios(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    result = await db.execute(
        select(Usuario).order_by(Usuario.data_criacao.desc())
    )
    usuarios = result.scalars().all()
    
    return [
        {
            "id": u.id,
            "nome": u.nome,
            "email": u.email,
            "ativo": u.ativo,
            "is_admin": u.is_admin,
            "data_criacao": u.data_criacao.isoformat() if u.data_criacao else None
        }
        for u in usuarios
    ]


# 🔄 Ativar/Inativar usuário
@router.patch("/{usuario_id}/status")
async def alternar_status(
    usuario_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    usuario = await db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Não permite inativar a si mesmo
    if usuario.id == admin.id:
        raise HTTPException(status_code=400, detail="Não pode inativar sua própria conta")
    
    usuario.ativo = not usuario.ativo
    await db.commit()
    await registrar_log(
        db=db,
        usuario=admin,
        acao=f"{'Ativou' if usuario.ativo else 'Inativou'} o usuário: {usuario.nome}",
        modulo="usuarios",
        detalhes={"usuario_id": usuario.id, "novo_status": usuario.ativo},
        request=request,
    )
    return {"sucesso": True, "ativo": usuario.ativo}


# 👑 Tornar administrador
@router.patch("/{usuario_id}/admin")
async def tornar_admin(
    usuario_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    usuario = await db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    usuario.is_admin = True
    await db.commit()
    await registrar_log(
        db=db,
        usuario=admin,
        acao=f"Concedeu privilégio de admin para: {usuario.nome}",
        modulo="usuarios",
        detalhes={"usuario_id": usuario.id},
        request=request,
    )
    return {"sucesso": True, "is_admin": True}


# ❌ Remover administrador
@router.patch("/{usuario_id}/admin/remover")
async def remover_admin(
    usuario_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    usuario = await db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Não pode remover a si mesmo
    if usuario.id == admin.id:
        raise HTTPException(status_code=400, detail="Não pode remover seu próprio acesso de admin")
    
    usuario.is_admin = False
    await db.commit()
    await registrar_log(
        db=db,
        usuario=admin,
        acao=f"Removeu privilégio de admin de: {usuario.nome}",
        modulo="usuarios",
        detalhes={"usuario_id": usuario.id},
        request=request,
    )
    return {"sucesso": True, "is_admin": False}

