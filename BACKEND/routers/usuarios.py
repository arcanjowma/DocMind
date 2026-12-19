 
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from datetime import timedelta
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from database import get_db
from models import Usuario
from schemas import UsuarioCreate, UsuarioResponse, Token
from auth import ALGORITHM, SECRET_KEY, criar_token_acesso
from utils import hash_senha, verificar_senha
from routers.admin_auditoria import registrar_log


# ✅ Modelo de dados para login em JSON
class LoginEntrada(BaseModel):
    username: str
    password: str


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credenciais_invalidas
    except JWTError:
        raise credenciais_invalidas
    
    resultado = await db.execute(select(Usuario).where(Usuario.email == email))
    usuario = resultado.scalar_one_or_none()
    if usuario is None:
        raise credenciais_invalidas
    return usuario


router = APIRouter(prefix="/auth", tags=["Autenticação"])


# ✅ Registro
@router.post("/registro", status_code=status.HTTP_201_CREATED)
async def registro(usuario: UsuarioCreate, db: AsyncSession = Depends(get_db)):
    resultado = await db.execute(select(Usuario).where(Usuario.email == usuario.email))
    if resultado.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")
    
    
    novo_usuario = Usuario(
        nome=usuario.nome,
        email=usuario.email,
        senha_hash=hash_senha(usuario.senha)
    )
    db.add(novo_usuario)
    await db.commit()         
    await db.refresh(novo_usuario)  
    
    return {"mensagem": "Usuário criado com sucesso"}




# ✅ Login que aceita JSON
@router.post("/login")
async def login(
    dados: LoginEntrada,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    resultado = await db.execute(select(Usuario).where(Usuario.email == dados.username))
    usuario = resultado.scalar_one_or_none()
    
    if not usuario or not verificar_senha(dados.password, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos"
        )
    
    await registrar_log(
        db=db,
        usuario=usuario,
        acao="Fez login no sistema",
        modulo="autenticacao",
        request=request,
    )

    token = criar_token_acesso(
        data={"sub": usuario.email},
        expires_delta=timedelta(minutes=60*24*7)
    )
    return {"access_token": token, "token_type": "bearer"}


# ✅ Dados do usuário logado
@router.get("/me", response_model=UsuarioResponse)
async def ler_usuario_atual(usuario: Usuario = Depends(get_current_user)):
    return usuario
