 
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.infrastructure.database import get_db
from app.infrastructure.models import User, Document, Conversation
from app.api.dependencies import get_current_user, verificar_perfil

router = APIRouter()

@router.get("/dashboard")
def painel_admin(
    db: Session = Depends(get_db),
    usuario: User = Depends(verificar_perfil(["admin"]))
):
    total_usuarios = db.query(User).count()
    total_documentos = db.query(Document).count()
    total_conversas = db.query(Conversation).count()
    return {
        "total_usuarios": total_usuarios,
        "total_documentos": total_documentos,
        "total_conversas": total_conversas
    }
