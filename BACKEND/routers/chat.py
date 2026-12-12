from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models import Usuario, Documento
from auth import get_current_user
from services.rag_service import perguntar_ia_openrouter



router = APIRouter(prefix="/chat", tags=["Chat com IA"])


class PerguntaInput(BaseModel):
    pergunta: str
    documento_id: int | None = None

@router.post("/perguntar")
async def perguntar_ia(
    entrada: PerguntaInput,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user)
):
    contexto = None
    nome_arquivo = None
    
    if entrada.documento_id:
        doc = await db.get(Documento, entrada.documento_id)
        if not doc or doc.usuario_id != usuario_atual.id:
            raise HTTPException(status_code=404, detail="Documento não encontrado")
        
        nome_arquivo = doc.nome_arquivo
        
        # ✅ Usando a nova busca inteligente
        try:
            from services.rag_service import montar_contexto_para_ia
            contexto = montar_contexto_para_ia(doc.id, doc.nome_arquivo, entrada.pergunta)
        except Exception as e:
            print(f"⚠️ Não foi possível carregar o contexto: {e}")
            contexto = None
    
    contexto = contexto or ""
    print(f"📤 CONTEXTO ENVIADO PARA IA:\n{contexto[:800]}\n---")
    mensagens = [
        {
            "role": "system",
            "content": """Você é um assistente que responde SOMENTE com base no conteúdo do documento fornecido.
- Se a informação estiver no documento: use as palavras exatas ou reescreva com clareza
- Se NÃO estiver no documento: diga: "Não encontrei essa informação no documento fornecido."
- NÃO invente informações que não estão no documento."""
        },
        {
            "role": "user",
            "content": f"""=== CONTEÚDO DO DOCUMENTO ===
{contexto}
============================

Pergunta: {entrada.pergunta}

Responda usando APENAS as informações do documento acima."""
        }
    ]

    resultado_ia = await perguntar_ia_openrouter(mensagens)

    if "erro" in resultado_ia:
        raise HTTPException(status_code=502, detail=resultado_ia["erro"])
    
    return {
        "resposta": resultado_ia["resposta"],
        "modelo_usado": resultado_ia["modelo_usado"],
        "origem": nome_arquivo
    }

