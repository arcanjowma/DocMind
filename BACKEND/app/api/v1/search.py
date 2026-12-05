 
from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from pydantic import BaseModel
from app.api.dependencies import get_current_user

router = APIRouter()

class BuscaRequest(BaseModel):
    termo: str
    categoria_id: Optional[int] = None

@router.post("/")
async def buscar(
    dados: BuscaRequest,
    usuario = Depends(get_current_user)
):
    return {
        "termo": dados.termo,
        "categoria_id": dados.categoria_id,
        "mensagem": "Busca semântica pronta — integrar com RAGService"
    }
