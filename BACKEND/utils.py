 
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
from passlib.context import CryptContext


# 🔑 Configurações do Token
SECRET_KEY = "docmind_chave_secreta_2026_troque_por_algo_seguro_em_producao"  # Você pode mudar isso
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 dias


# 🔐 Configuração de criptografia de senhas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_senha(senha: str) -> str:
    """Criptografa uma senha para salvar no banco"""
    return pwd_context.hash(senha)


def verificar_senha(senha_digitada: str, senha_salva: str) -> bool:
    """Compara a senha digitada com a senha criptografada"""
    return pwd_context.verify(senha_digitada, senha_salva)


def criar_token_acesso(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Cria um token JWT de acesso"""
    dados_a_criptografar = data.copy()
    
    if expires_delta:
        expiracao = datetime.utcnow() + expires_delta
    else:
        expiracao = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    dados_a_criptografar.update({"exp": expiracao})
    token = jwt.encode(dados_a_criptografar, SECRET_KEY, algorithm=ALGORITHM)
    return token

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database import get_db
from models import Usuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# ✅ Adicione suas chaves aqui (IGUAIS nos dois arquivos!)
SECRET_KEY = "docmind_chave_secreta_2026_troque_por_algo_seguro_em_producao"
ALGORITHM = "HS256"

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Não foi possível validar as credenciais",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    usuario = result.scalar_one_or_none()
    
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return usuario


from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import os
from dotenv import load_dotenv

load_dotenv()

def enviar_email_recuperacao(destinatario: str, nome_usuario: str, link_reset: str):
    servidor = os.getenv("SMTP_SERVER")
    porta = int(os.getenv("SMTP_PORT", 587))
    remetente = os.getenv("SMTP_EMAIL")
    senha = os.getenv("SMTP_PASSWORD")
    
    assunto = "🔑 Recuperação de Senha — DocMind"
    
    html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #5B21B6;">Olá, {nome_usuario}!</h2>
            <p>Recebemos um pedido para redefinir sua senha do DocMind.</p>
            <p>Clique no botão abaixo para criar uma nova senha:</p>
            <p style="text-align: center; margin: 30px 0;">
                <a href="{link_reset}" style="background: #5B21B6; color: white; padding: 12px 30px; border-radius: 8px; text-decoration: none; font-weight: bold;">
                    Redefinir Senha
                </a>
            </p>
            <p style="color: #6B7280; font-size: 14px;">
                Se você não solicitou isso, ignore este e-mail. O link expira em 1 hora e só pode ser usado uma vez.
            </p>
            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;">
            <p style="color: #9CA3AF; font-size: 12px;">DocMind — Sua biblioteca inteligente com IA</p>
        </body>
    </html>
    """
    
    mensagem = MIMEMultipart("alternative")
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    
    mensagem.attach(MIMEText(html, "html"))
    
    try:
        with smtplib.SMTP(servidor, porta) as servidor_smtp:
            servidor_smtp.starttls()
            servidor_smtp.login(remetente, senha)
            servidor_smtp.send_message(mensagem)
        return True
    except Exception as e:
        print(f"Erro ao enviar e-mail: {e}")
        return False
