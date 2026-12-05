 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from app.infrastructure.database import get_db
from app.infrastructure.models import User
from app.api.dependencies import get_current_user, verificar_perfil
from app.schemas.user import UserResponse
from app.infrastructure.models import PerfilUsuario

router = APIRouter()

@router.get("/me", response_model=UserResponse)
def ler_perfil(usuario: User = Depends(get_current_user)):
    return usuario

@router.get("/", response_model=List[UserResponse])
def listar_usuarios(
    db: Session = Depends(get_db),
    usuario: User = Depends(verificar_perfil(["admin"]))
):
    return db.query(User).all()

@router.delete("/{usuario_id}", status_code=204)
def remover_usuario(
    usuario_id: UUID,
    db: Session = Depends(get_db),
    usuario_atual: User = Depends(verificar_perfil(["admin"]))
):
    usuario_alvo = db.query(User).filter(User.id == usuario_id).first()
    if not usuario_alvo:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    if usuario_alvo.id == usuario_atual.id:
        raise HTTPException(status_code=400, detail="Não é possível remover a si mesmo")
    db.delete(usuario_alvo)
    db.commit()
    return None
