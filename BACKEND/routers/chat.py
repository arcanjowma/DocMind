from services.rag_service import montar_contexto_para_ia
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models import Usuario, Documento
from auth import get_current_user



router = APIRouter(prefix="/chat", tags=["Chat com IA"])


class PerguntaInput(BaseModel):
    pergunta: str
    documento_id: int | None = None

async def responder_com_contexto(pergunta: str, contexto: str = None, nome_arquivo: str = None) -> str:
    """Monta o prompt e envia para a IA com contexto melhorado"""
    
    if contexto and nome_arquivo:
        prompt = f"""Você é um assistente especialista em analisar documentos.

📄 Sobre o documento: {nome_arquivo}

📝 Trechos relevantes encontrados:
{contexto}

❓ Pergunta: {pergunta}

📋 INSTRUÇÕES:
1. Responda baseando-se SOMENTE nas informações dos trechos acima.
2. Se a informação NÃO estiver presente, diga claramente: "Não encontrei essa informação no documento."
3. Não invente dados, datas ou regras.
4. Seja claro, direto e completo. Cite detalhes quando possível.
5. Se houver informação suficiente, organize sua resposta em tópicos.

✅ Resposta:"""
    else:
        prompt = f"""Você é um assistente prestativo e claro.

❓ Pergunta: {pergunta}

✅ Resposta:"""
    
    from services.rag_service import perguntar_ia_local
    resposta = await perguntar_ia_local(prompt)
    return resposta

# ✅ A SUA FUNÇÃO JÁ EXISTE — VEM DEPOIS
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
    
    resposta_texto = await responder_com_contexto(
        pergunta=entrada.pergunta,
        contexto=contexto,
        nome_arquivo=nome_arquivo
    )
    
    return {
        "resposta": resposta_texto,
        "origem": nome_arquivo
    }

