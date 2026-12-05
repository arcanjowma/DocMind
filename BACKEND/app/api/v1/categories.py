 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.infrastructure.database import get_db
from app.infrastructure.models import Category, User
from app.api.dependencies import get_current_user, verificar_perfil

router = APIRouter()

class CategoryCreate(BaseModel):
    nome: str

class CategoryResponse(BaseModel):
    id: int
    nome: str

    class Config:
        from_attributes = True

@router.get("/", response_model=List[CategoryResponse])
def listar_categorias(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.nome).all()

@router.post("/", response_model=CategoryResponse, status_code=201)
def criar_categoria(
    dados: CategoryCreate,
    db: Session = Depends(get_db),
    usuario: User = Depends(verificar_perfil(["admin", "supervisor"]))
):
    if db.query(Category).filter(Category.nome == dados.nome).first():
        raise HTTPException(status_code=400, detail="Categoria já existe")
    categoria = Category(nome=dados.nome)
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria

@router.delete("/{categoria_id}", status_code=204)
def remover_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    usuario: User = Depends(verificar_perfil(["admin"]))
):
    categoria = db.query(Category).get(categoria_id)
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    db.delete(categoria)
    db.commit()
    return None
