from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta

SECRET_KEY = "sua_chave_secreta_aqui"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_senha(senha: str):
    return pwd_context.hash(senha)

def verificar_senha(senha: str, senha_hash: str):
    return pwd_context.verify(senha, senha_hash)

def criar_token_acesso(dados: dict, expiracao: timedelta | None = None):
    dados_codificados = dados.copy()
    if expiracao:
        exp = datetime.utcnow() + expiracao
    else:
        exp = datetime.utcnow() + timedelta(minutes=15)
    dados_codificados.update({"exp": exp})
    token_jwt = jwt.encode(dados_codificados, SECRET_KEY, algorithm=ALGORITHM)
    return token_jwt

