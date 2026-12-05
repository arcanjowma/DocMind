 
from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime
from typing import Optional
from app.infrastructure.models import PerfilUsuario

class UserBase(BaseModel):
    nome: str
    email: EmailStr

class UserCreate(UserBase):
    senha: str

class UserResponse(UserBase):
    id: UUID
    perfil: PerfilUsuario
    ativo: bool
    created_at: datetime

    class Config:
        from_attributes = True
