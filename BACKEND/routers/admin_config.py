from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from pydantic import BaseModel

from database import get_db
from models import Documento, Usuario
from auth import get_current_user
from routers.admin_auditoria import registrar_log

router = APIRouter(prefix="/admin/config", tags=["Admin - Configurações"])

async def get_current_admin(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return current_user


# Modelo de configurações
class SistemaConfig(BaseModel):
    nome_sistema: str = "DocMind"
    descricao: str = "Sistema de Gerenciamento de Documentos com IA"
    max_arquivos_usuario: int = 50
    tamanho_max_mb: int = 20
    permitir_cadastro_publico: bool = True
    modo_manutencao: bool = False


# Armazenamento temporário em memória (pode mover para banco depois)
configuracao = SistemaConfig()


# ⚙️ Obter configurações
@router.get("/")
async def obter_config(admin: Usuario = Depends(get_current_admin)):
    return configuracao.model_dump()


# 💾 Atualizar configurações
@router.put("/")
async def atualizar_config(
    novas_config: SistemaConfig,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    global configuracao
    configuracao = novas_config
    await registrar_log(
        db=db,
        usuario=admin,
        acao="Atualizou as configurações do sistema",
        modulo="configuracoes",
        detalhes=novas_config.model_dump(),
        request=request,
    )
    return {"sucesso": True, "config": configuracao.model_dump()}


# 📊 Informações do Sistema
@router.get("/sistema-info")
async def info_sistema(
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(get_current_admin)
):
    total_usuarios = await db.scalar(select(func.count(Usuario.id)))
    usuarios_ativos = await db.scalar(select(func.count(Usuario.id)).where(Usuario.ativo == True))
    total_documentos = await db.scalar(select(func.count(Documento.id)))
    
    return {
        "versao": "2.2.0",
        "ambiente": "Produção",
        "banco_dados": "Neon PostgreSQL",
        "total_usuarios": total_usuarios or 0,
        "usuarios_ativos": usuarios_ativos or 0,
        "total_documentos": total_documentos or 0
    }
 
