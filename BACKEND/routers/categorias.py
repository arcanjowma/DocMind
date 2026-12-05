from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database import get_db
from models import Categoria, Usuario
from schemas import CategoriaCreate, CategoriaResponse, CategoriaUpdate
from auth import get_current_user


router = APIRouter(prefix="/categorias", tags=["Categorias"])


# ✅ LISTAR TODAS — SEM barra
@router.get("", response_model=List[CategoriaResponse])
async def listar_categorias(
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    resultado = await db.execute(
        select(Categoria).where(Categoria.usuario_id == usuario.id)
    )
    return resultado.scalars().all()


# ✅ CRIAR
@router.post("", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
async def criar_categoria(
    categoria: CategoriaCreate,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    nova_categoria = Categoria(
        **categoria.model_dump(),
        usuario_id=usuario.id
    )
    db.add(nova_categoria)
    await db.commit()
    await db.refresh(nova_categoria)
    return nova_categoria


# ✅ OBTER UMA POR ID
@router.get("/{categoria_id}", response_model=CategoriaResponse)
async def obter_categoria(
    categoria_id: int,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    resultado = await db.execute(
        select(Categoria).where(
            Categoria.id == categoria_id,
            Categoria.usuario_id == usuario.id
        )
    )
    categoria = resultado.scalar_one_or_none()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    return categoria


# ✅ ATUALIZAR
@router.put("/{categoria_id}", response_model=CategoriaResponse)
async def atualizar_categoria(
    categoria_id: int,
    dados: CategoriaUpdate,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    resultado = await db.execute(
        select(Categoria).where(
            Categoria.id == categoria_id,
            Categoria.usuario_id == usuario.id
        )
    )
    categoria = resultado.scalar_one_or_none()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    
    for chave, valor in dados.model_dump(exclude_unset=True).items():
        setattr(categoria, chave, valor)
    
    await db.commit()
    await db.refresh(categoria)
    return categoria


# ✅ EXCLUIR
@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_categoria(
    categoria_id: int,
    db: AsyncSession = Depends(get_db),
    usuario = Depends(get_current_user)
):
    resultado = await db.execute(
        select(Categoria).where(
            Categoria.id == categoria_id,
            Categoria.usuario_id == usuario.id
        )
    )
    categoria = resultado.scalar_one_or_none()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    
    await db.delete(categoria)
    await db.commit()
