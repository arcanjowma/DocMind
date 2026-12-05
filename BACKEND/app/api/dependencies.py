from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.infrastructure.database import get_db
from app.core.security import decodificar_token
from app.infrastructure.models import User

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou não fornecido",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decodificar_token(credentials.credentials)
    if not payload:
        raise credentials_exception
    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    if not user.ativo:
        raise HTTPException(status_code=403, detail="Usuário inativo")
    return user

def verificar_perfil(perfis_permitidos: list):
    def _verificar(user: User = Depends(get_current_user)):
        if user.perfil not in perfis_permitidos:
            raise HTTPException(status_code=403, detail="Permissão insuficiente")
        return user
    return _verificar
