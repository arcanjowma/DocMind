from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
import os
import logging
from dotenv import load_dotenv
from database import get_db
from models import Usuario, ResetSenha
from app.core.security import gerar_hash as get_password_hash

from utils.email import (
    EmailConfigurationError,
    enviar_email_recuperacao,
    validar_configuracao_email,
)

load_dotenv()
router = APIRouter(prefix="/recuperar-senha", tags=["Recuperação de Senha"])

logger = logging.getLogger(__name__)
FRONTEND_URL = os.getenv("FRONTEND_URL", "").strip()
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
    await db.begin()

    email_configurado = True
    try:
        validar_configuracao_email(FRONTEND_URL)
    except EmailConfigurationError as erro:
        logger.warning(
            "E-mail não configurado — link não será enviado por e-mail: %s", erro
        )
        email_configurado = False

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
    link_reset = f"{FRONTEND_URL.rstrip('/')}/redefinir-senha.html?token={token}"
    
    if email_configurado:
        bg_tasks.add_task(
            enviar_email_recuperacao, usuario.email, usuario.nome, link_reset
        )
    elif os.getenv("ENVIRONMENT", "").lower() == "development":
        logger.info("Link de recuperação para %s: %s", usuario.email, link_reset)
    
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

