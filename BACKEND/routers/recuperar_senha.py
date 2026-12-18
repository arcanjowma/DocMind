from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt
import uuid
import os
from dotenv import load_dotenv
from database import get_db
from models import Usuario, ResetSenha
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


from security import get_password_hash

from utils.email import enviar_email_recuperacao

load_dotenv()
router = APIRouter(prefix="/recuperar-senha", tags=["Recuperação de Senha"])

RESET_SECRET_KEY = os.getenv("RESET_SECRET_KEY", "mudar-para-chave-segura")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5500")
RESET_TOKEN_EXPIRE_HOURS = 1

# Schemas
class SolicitarReset(BaseModel):
    email: EmailStr

class ConfirmarReset(BaseModel):
    token: str
    nova_senha: str

# 1. Solicitar recuperação
@router.post("/solicitar")
async def solicitar_reset(
    dados: SolicitarReset,
    bg_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # Busca usuário
    resultado = await db.execute(select(Usuario).where(Usuario.email == dados.email))
    usuario = resultado.scalar_one_or_none()
    
    # Sempre retorna sucesso, mesmo se e-mail não existir (segurança)
    if not usuario:
        return {"mensagem": "Se este e-mail existir, enviaremos um link de recuperação"}
    
    # Cancela tokens anteriores não usados
    await db.execute(
        ResetSenha.__table__.update()
        .where((ResetSenha.usuario_id == usuario.id) & (ResetSenha.usado_em.is_(None)))
        .values(usado_em=datetime.utcnow())
    )
    
    # Cria novo token
    token = str(uuid.uuid4())
    expira_em = datetime.utcnow() + timedelta(hours=RESET_TOKEN_EXPIRE_HOURS)
    
    reset = ResetSenha(
        usuario_id=usuario.id,
        token=token,
        expira_em=expira_em
    )
    db.add(reset)
    await db.commit()
    
    # Monta link
    link_reset = f"{FRONTEND_URL}/redefinir-senha.html?token={token}"
    
    # Envia e-mail em segundo plano
    bg_tasks.add_task(enviar_email_recuperacao, usuario.email, usuario.nome, link_reset)
    
    return {"mensagem": "Se este e-mail existir, enviaremos um link de recuperação"}

# 2. Verificar token
@router.get("/verificar/{token}")
async def verificar_token(token: str, db: AsyncSession = Depends(get_db)):
    resultado = await db.execute(
        select(ResetSenha)
        .where(
            (ResetSenha.token == token) &
            (ResetSenha.expira_em > datetime.utcnow()) &
            (ResetSenha.usado_em.is_(None))
        )
    )
    reset = resultado.scalar_one_or_none()
    
    if not reset:
        raise HTTPException(status_code=400, detail="Token inválido ou expirado")
    
    return {"valido": True, "usuario_id": reset.usuario_id}

# 3. Redefinir senha
@router.post("/confirmar")
async def confirmar_reset(
    dados: ConfirmarReset,
    db: AsyncSession = Depends(get_db)
):
    # Busca token válido
    resultado = await db.execute(
        select(ResetSenha)
        .where(
            (ResetSenha.token == dados.token) &
            (ResetSenha.expira_em > datetime.utcnow()) &
            (ResetSenha.usado_em.is_(None))
        )
    )
    reset = resultado.scalar_one_or_none()
    
    if not reset:
        raise HTTPException(status_code=400, detail="Token inválido ou expirado")
    
    # Atualiza senha
    resultado_usuario = await db.execute(select(Usuario).where(Usuario.id == reset.usuario_id))
    usuario = resultado_usuario.scalar_one()
    
    usuario.senha_hash = get_password_hash(dados.nova_senha)
    reset.usado_em = datetime.utcnow()
    
    await db.commit()
    
    return {"mensagem": "Senha redefinida com sucesso! Faça login com sua nova senha"}

